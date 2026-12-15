use super::{Handle, avif, bytes, checked, rgba_layout};
use crate::{
    Metadata, exif,
    png_image::MAX_BYTES,
    resize::{Raster, check_dimensions},
};
use anyhow::{Context, Result, ensure};
use fast_image_resize::{PixelType, images::Image};
use heifer::heifer_isobmff::{HeifFile, boxes::Property};

pub(crate) struct Header {
    pub size: (u32, u32),
    pub color: png::ColorType,
    pub metadata: Metadata,
}

// MIAF applies the counterclockwise rotation before the mirror. Map both to
// one display transform, even if the same orientation is also written in EXIF.
fn orientation(image: &avif::avifImage) -> Result<u8> {
    let flags = image.transformFlags;
    ensure!(
        flags & avif::AVIF_TRANSFORM_CLAP == 0,
        "AVIF mit einem Bildausschnitt im Container wird noch nicht unterstützt"
    );
    ensure!(
        flags & avif::AVIF_TRANSFORM_PASP == 0
            || image.pasp.hSpacing == image.pasp.vSpacing && image.pasp.hSpacing != 0,
        "AVIF benötigt quadratische Pixel"
    );
    let angle = if flags & avif::AVIF_TRANSFORM_IROT == 0 {
        0
    } else {
        image.irot.angle
    };
    let orientations = if flags & avif::AVIF_TRANSFORM_IMIR == 0 {
        [1, 8, 3, 6]
    } else if image.imir.axis == 0 {
        [4, 5, 2, 7]
    } else {
        ensure!(image.imir.axis == 1, "Ungültige AVIF-Spiegelung");
        [2, 7, 4, 5]
    };
    orientations
        .get(angle as usize)
        .copied()
        .context("Ungültige AVIF-Drehung")
}

fn container(data: &[u8]) -> Result<()> {
    ensure!(super::has_signature(data), "AVIF-Dateikopf fehlt");
    let file = HeifFile::parse(data).context("AVIF-Container ist unvollständig oder ungültig")?;
    ensure!(
        !file.file_type.has_brand(b"avis"),
        "AVIF-Animationen werden noch nicht unterstützt"
    );
    ensure!(
        !file.file_type.has_brand(b"tmap") && !file.items.iter().any(|i| i.item_type.0 == *b"tmap"),
        "AVIF mit HDR-Gainmap wird noch nicht unterstützt"
    );
    ensure!(
        file.top_level_image_ids().len() == 1,
        "AVIF-Import erfordert ein einzelnes Hauptbild"
    );
    let id = file.primary_id;
    ensure!(
        matches!(&file.item(id)?.item_type.0, b"av01" | b"grid"),
        "AVIF-Import erfordert ein AV1-Bild oder Bildraster"
    );
    for item in &file.items {
        if matches!(&item.item_type.0, b"av01" | b"grid") {
            for prop in file.item_properties(item.id)? {
                if let Property::PixelInfo(depths) = prop {
                    ensure!(
                        depths.iter().all(|&d| d == 8),
                        "AVIF-Import erfordert 8 Bit je Kanal einschließlich Alpha"
                    );
                }
            }
        }
    }
    Ok(())
}

fn validate(image: &avif::avifImage) -> Result<()> {
    check_dimensions(image.width, image.height, PixelType::U8x4)?;
    ensure!(image.depth == 8, "AVIF-Import erfordert 8 Bit je Kanal");
    ensure!(
        image.alphaPremultiplied == 0,
        "AVIF mit vormultipliziertem Alpha wird noch nicht unterstützt"
    );
    ensure!(
        image.gainMap.is_null()
            && image.clli.maxCLL == 0
            && image.clli.maxPALL == 0
            && !matches!(image.transferCharacteristics, 16 | 18),
        "AVIF mit HDR wird noch nicht unterstützt"
    );
    // libavif expands limited range and converts YUV to RGB, but does not
    // transform primaries or transfer curves. Never silently label them sRGB.
    ensure!(
        image.icc.size != 0
            || (image.colorPrimaries == avif::AVIF_COLOR_PRIMARIES_BT709 as u16
                && image.transferCharacteristics
                    == avif::AVIF_TRANSFER_CHARACTERISTICS_SRGB as u16),
        "AVIF benötigt sRGB-Farbangaben oder ein passendes ICC-Profil"
    );
    ensure!(
        matches!(
            image.yuvRange,
            avif::AVIF_RANGE_FULL | avif::AVIF_RANGE_LIMITED
        ) && (image.yuvFormat == avif::AVIF_PIXEL_FORMAT_YUV400
            || matches!(image.matrixCoefficients, 1 | 5 | 6 | 9)
            || image.matrixCoefficients == 0
                && image.yuvFormat == avif::AVIF_PIXEL_FORMAT_YUV444
                && image.yuvRange == avif::AVIF_RANGE_FULL),
        "AVIF-Farbmatrix oder Wertebereich wird nicht unterstützt"
    );
    orientation(image)?;
    Ok(())
}

// The memory reader borrows data and owns its image until the callback returns.
// Header-only queries for scheduling, naming and copying never decode AV1 planes.
fn read<T>(
    data: &[u8],
    pixels: bool,
    use_image: impl FnOnce(&avif::avifImage, bool) -> Result<T>,
) -> Result<T> {
    ensure!(data.len() <= MAX_BYTES, "AVIF-Datei überschreitet 128 MiB");
    container(data)?;
    unsafe {
        let mut owner = Handle::new(avif::avifDecoderCreate(), avif::avifDecoderDestroy)?;
        let reader = owner.ptr.as_mut();
        reader.maxThreads = 1;
        reader.imageDimensionLimit = avif::AVIF_DEFAULT_IMAGE_DIMENSION_LIMIT;
        reader.imageSizeLimit = (MAX_BYTES / 4) as u32;
        reader.imageCountLimit = 1;
        checked(avif::avifDecoderSetIOMemory(
            reader,
            data.as_ptr(),
            data.len(),
        ))?;
        checked(avif::avifDecoderParse(reader))
            .context("AVIF-Bildkopf oder Bildmaße sind ungültig")?;
        ensure!(
            reader.imageCount == 1 && reader.imageSequenceTrackPresent == 0,
            "AVIF-Animationen werden noch nicht unterstützt"
        );
        let image = reader.image.as_ref().context("AVIF-Bild fehlt")?;
        validate(image)?;
        let alpha = reader.alphaPresent != 0;
        if pixels {
            let shape = (image.width, image.height);
            checked(avif::avifDecoderNextImage(reader))
                .context("AVIF-Bilddaten sind unvollständig oder ungültig")?;
            let decoded = reader.image.as_ref().context("AVIF-Bild fehlt")?;
            validate(decoded)?;
            ensure!(
                shape == (decoded.width, decoded.height) && alpha == !decoded.alphaPlane.is_null(),
                "AVIF-Bildmaße oder Alphakanal widersprechen dem Bildkopf"
            );
        }
        use_image(reader.image.as_ref().context("AVIF-Bild fehlt")?, alpha)
    }
}

fn color(image: &avif::avifImage, alpha: bool) -> png::ColorType {
    let gray = image.yuvFormat == avif::AVIF_PIXEL_FORMAT_YUV400
        && (image.icc.size == 0 || unsafe { bytes(&image.icc) }.get(16..20) == Some(b"GRAY"));
    match (gray, alpha) {
        (true, true) => png::ColorType::GrayscaleAlpha,
        (true, false) => png::ColorType::Grayscale,
        (false, true) => png::ColorType::Rgba,
        (false, false) => png::ColorType::Rgb,
    }
}

fn metadata(image: &avif::avifImage) -> Result<Metadata> {
    // All buffers below are owned by the live decoder. Copy only the TIFF
    // payload, excluding any Exif prefix stored ahead of the TIFF header.
    unsafe {
        let exif = bytes(&image.exif);
        let xmp = bytes(&image.xmp);
        let icc = bytes(&image.icc);
        let mut offset = 0;
        if !exif.is_empty() {
            checked(avif::avifGetExifTiffHeaderOffset(
                exif.as_ptr(),
                exif.len(),
                &mut offset,
            ))?;
        }
        Ok(Metadata {
            exif: (!exif.is_empty()).then(|| exif[offset..].to_vec()),
            xmp: (!xmp.is_empty()).then(|| xmp.strip_suffix(&[0]).unwrap_or(xmp).to_vec()),
            icc: (!icc.is_empty()).then(|| icc.to_vec()),
        })
    }
}

pub(crate) fn header(data: &[u8], naming: bool) -> Result<Header> {
    read(data, false, |image, alpha| {
        Ok(Header {
            size: exif::oriented_size(image.width, image.height, orientation(image)?),
            color: color(image, alpha),
            metadata: if naming {
                metadata(image)?
            } else {
                Metadata::default()
            },
        })
    })
}

pub(crate) fn decode(data: &[u8]) -> Result<(Raster, Metadata)> {
    read(data, true, |image, alpha| {
        let mut rgb = rgba_layout(image);
        let mut pixels = Image::new(image.width, image.height, PixelType::U8x4);
        rgb.pixels = pixels.buffer_mut().as_mut_ptr();
        // check_dimensions bounded this packed buffer to width * height * 4.
        unsafe {
            checked(avif::avifImageYUVToRGB(image, &mut rgb))?;
        }
        let transform = orientation(image)?;
        if transform != 1 {
            pixels = exif::orient(&pixels, transform);
        }
        Ok((
            Raster {
                pixels,
                color: color(image, alpha),
            },
            metadata(image)?,
        ))
    })
}
