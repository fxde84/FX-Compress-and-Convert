# FX Compress & Convert in pictures

[Deutsch](../galerie.md) · **English** · [Project overview](../../README.md) · [Windows handbook](handbook.md)

These screenshots show the Windows build from the [0.3.0-rc.1 version proposal](https://github.com/fxde84/FX-Compress-and-Convert/pull/52). The [stable 0.2.0 download](https://github.com/fxde84/FX-Compress-and-Convert/releases/tag/v0.2.0) predates OBS stream copying, AVIF import and the AVIF size limit.

[Prepare a batch](#prepare-a-batch) · [Compare images](#compare-images) · [Review a batch](#review-a-batch) · [Choose an OBS track](#choose-an-obs-track) · [Convert audio](#convert-audio) · [Open AVIF images](#open-avif-images) · [Limit the output size](#limit-the-output-size)

## Prepare a batch

Open a folder or ZIP and select the images to convert. Choose **Convert to WebP · Keep dimensions** and a destination folder. Click **Create preview** to check the file names and dimensions on the right before exporting.

![Six selected PNG files and their planned WebP outputs](../screenshots/bilder-dunkel-en.png)

## Compare images

Open **Image preview** on a planned variant. Compare fine details such as the seams of the spacesuit at the same zoom level. The file sizes appear below the names. After export, **Compare images** opens the saved output.

![Original PNG and WebP preview at 2× zoom on a black background](../screenshots/vergleich-dunkel-en.png)

## Review a batch

After exporting, select **Open proof sheet**. Switch backgrounds to check transparent edges. Filter by status and click **Recheck files** if you have changed anything in the destination folder.

![Proof sheet with six WebP outputs at actual pixel size on a light background](../screenshots/pruefbogen-dunkel-en.png)

## Choose an OBS track

For a compatible H.264 MP4, select **MP4** and **Copy only**. This example keeps the second AAC track with the microphone and drops the game audio. To allow re-encoding if the copy is too large, select **Copy when possible** and enter your upload limit.

![MP4 export without re-encoding, with microphone track 2 and no upload limit](../screenshots/videoexport-dunkel-en.png)

## Convert audio

In **Audio**, add a WAV file. Choose **MP3** and a target bitrate, here 128 kbit/s. Check the destination path and click **Check export**. After exporting, the result on the right shows how much space the MP3 saves.

![WAV recording exported to MP3 at 128 kbit/s with a file size comparison](../screenshots/audioexport-dunkel-en.png)

## Open AVIF images

Open a folder of still AVIF images. Set the format filter on the left to **AVIF** and choose the output format in the middle, here **WebP**. Preview a variant before exporting the entire batch.

![Six AVIF sources with a preview of the planned WebP files](../screenshots/avif-import-dunkel-en.png)

## Limit the output size

Choose **AVIF** as the output format and open **More variant options**. The 6,000-byte limit applies to each file separately. With a quality range of 20–90, `Astronaut.avif` comes to 5,823 bytes at quality 61. If no tested quality fits, the app skips that output.

![AVIF export with a file size limit and the selected quality for each image](../screenshots/avif-limit-dunkel-en.png)
