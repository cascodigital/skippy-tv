# Android TV picture guide

Use this guide from the seat where you watch films, with the room at its usual brightness. Keep both remotes handy. The Shield remote navigates the tests and the television remote opens the picture controls. The app speaks Brazilian Portuguese or English. It uses the language chosen in Central, passed as the `lang` intent extra (`pt` or `en`), and otherwise follows the system. Any system language other than Portuguese gets English.

![Introduction on the Shield](screenshots/picture-guide-intro.png)

## Using the remote

Open **Apps → Ajustar imagem → Abrir menu** in Central, or launch **Ajustar imagem** from Android TV. Each test opens on its own page, which says what you will see, which TV setting to change and when it is right, next to drawings of wrong and right results. Start the test from there, or look at the exaggerated example first.

![Instruction page for one test](screenshots/picture-guide-test.png)

Choose **SDR** or **HDR10** in the left column. Start with SDR black and white. For HDR10, check the television’s signal information while the actual pattern is playing. Configuration memory varies with input, picture preset and television model. Record the original setting and verify its value in both modes before relying on separate settings.

![Test menu on the Shield](screenshots/picture-guide-menu.png)

| Action | Result |
|---|---|
| Arrows and OK | Focus a format or test and open it |
| OK during the example | Start the test |
| OK during the test | Hide or show the text |
| Right during the test | Open the page of the next test |
| Open the TV picture menu | Adjust one setting while the pattern stays on screen |
| Back on the Shield or Esc on a keyboard | Return to the test page, then to the list with that test focused |
| Wait five minutes | Return to the test page automatically |

## Pattern reference

| Tests (Portuguese names) | What to look for |
|---|---|
| Preto | Which near-black steps can you distinguish while the background still looks black? SDR includes below-black samples. |
| Branco (SDR), Altas luzes (HDR10) | Look for highlight steps merging. In HDR, note where tone mapping compresses the differences. Peak visibility depends on the display. |
| Nitidez | Look for bright halos alongside the line groups. Reduce sharpening and check the edges again. |
| Movimento | Compare smoothing settings on moving bars at 23.976 frames per second. Actual output cadence depends on the box and TV. |
| Vermelho, Verde, Azul, Ciano, Magenta, Amarelo | Each color gets its own ramp. The example uses wide steps. The reference uses seven levels from 70% to 100% of its test amplitude. Compare how the upper steps separate. |
| Filtro RGB | Use the TV’s channel-isolation control if available. Compare the visible bars with the combinations printed on screen, then turn the filter off. |
| Escala de cinza | Compare dark, middle and light grays for visible casts. A meter is needed to set a D65 white point or tune RGB gain and offset accurately. |
| Degradê | Look for abrupt bands in a neutral ramp and compare processing settings. |
| Enquadramento | Check all four borders for cropping and the circle for stretching. |
| Uniformidade | Inspect a plain gray field for fixed patches or differences across the panel. The reference deliberately fills the screen without labels. |

## Build and install

Requires Linux, Python 3 with Pillow and NumPy, fontconfig with a sans-serif font, FFmpeg and ffprobe with libx264 and libx265, zip, adb, and the Android toolchain used by the channel app. Under `ANDROID_BUILD_DIR`, the build expects a `jdk-*` directory, tools in `android-14/` and the platform in `android-34/android.jar`. Use an Android TV device running API 26 or later with a hardware video decoder suitable for the desired format.

From the repository root, generate the four source guides in an ignored build directory. The generator writes next to its own script. `--sem-texto` leaves only the patterns and bar numbers, because the app draws the instructions on top in the right language. Without it, the videos carry Portuguese text for use in an ordinary player. Keep the four output filenames intact for packaging.

```sh
mkdir -p dist/picture-guide
cp tools/ajustar-tv.py dist/picture-guide/
python3 dist/picture-guide/ajustar-tv.py --sem-texto
export ANDROID_BUILD_DIR=/path/to/android-build
export KEYSTORE=/path/to/signing.keystore
export KEYSTORE_PASS_FILE=/path/to/keystore-password-file
bash calibration-app/build.sh dist/picture-guide dist/picture-guide.apk
adb install -r dist/picture-guide.apk
adb shell am start -n dev.skippy.calibration/.Guide
```

Central detects the installed activity when it builds its Apps menu. Reopen Central if an older page is still loaded. The standalone app carries its own assets and works offline.

## Implementation and verification

`tools/ajustar-tv.py` generates 3840×2160 limited-range Rec.709 SDR and 10-bit BT.2020/PQ HDR10 guides. It checks decoded black and white samples and color-patch centers against the requested digital levels. `calibration-app/pack.py` reads the chapter map, checks each phase duration, holds static samples and repeats motion sequences. `Guide.java` plays packaged MP4s on an Android video surface and draws the text overlay and handles focus, return and timeout. `Sketch.java` draws the wrong and right illustrations. All copy lives in `res/values/strings.xml` (English) and `res/values-pt/strings.xml`. Backgrounding the app releases the player.

For a device check, open **SDR → Vermelho**, start the test and press Back twice. Focus should return to **Vermelho**. Repeat using Esc, and verify HDR detection from the TV during an HDR10 pattern. HDR10 needs a device with 10-bit HEVC decoding, which the Android emulator lacks. The digital checks establish what the player is fed. Absolute color accuracy, white balance and panel luminance require a reference instrument.
