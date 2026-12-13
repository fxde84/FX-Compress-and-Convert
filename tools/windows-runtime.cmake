# Rust uses the release CRT even in debug builds. With CMP0091 enabled,
# libavif would otherwise select the DLL runtime despite the /MT flag.
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded" CACHE STRING "MSVC runtime for native codecs")

# Let libjpeg-turbo inherit the runtime above. Its default (OFF) overrides
# CMAKE_MSVC_RUNTIME_LIBRARY with MultiThreadedDebug in debug builds.
if(CMAKE_PROJECT_NAME STREQUAL "libjpeg-turbo")
    set(WITH_CRT_DLL ON)
endif()
