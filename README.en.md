# GuitarLab · Guitar Theory & Ear Training

[简体中文](README.md) · **English**

GuitarLab is a Windows desktop app for guitarists. It combines five interactive theory and ear training modules with timed practice sessions. It runs offline using only the Python standard library.

I built GuitarLab for my own daily practice. It’s my first programming project, developed with help from Codex.

**The app is in Simplified Chinese.** This guide includes the Chinese menu labels so you can match them to the controls on screen.

## Installation and launch (Windows)

### Standalone app · Windows x64

1. Open **Releases** on the GitHub repository page. Under **Assets** in the latest release, download `GuitarLab.exe`.
2. Save the file in a folder of your choice and double-click it. No Python installation or source files are required.

GuitarLab saves progress and settings in `%LOCALAPPDATA%\GuitarLab\progress.json`. To update, close the app and replace the old EXE with the new one.

If no EXE is available yet, follow the instructions below. **Code → Download ZIP** downloads the source code.

### Run from source

1. **Install Python.** Download [Python 3.10 or later for Windows](https://www.python.org/downloads/windows/). If the installer offers **Add python.exe to PATH**, select it. Include Tcl/Tk. Skip this step if you already have a compatible installation.
2. **Download GuitarLab.** On the repository home page, select **Code → Download ZIP**. Right-click the ZIP file and choose **Extract All**.
3. **Launch the app.** Open the extracted folder containing `app.py` and double-click `启动 GuitarLab.bat`. The CAGED fretboard should appear. Use the same file to launch GuitarLab next time.

<details>
<summary>Trouble running from source or finding Python?</summary>

In the folder containing `app.py`, type `cmd` in the File Explorer address bar and press Enter. Run these commands one at a time to check the Python version and see any errors.

```bat
python --version
python app.py
```

- If Windows cannot find `python` or opens the Microsoft Store, try `py app.py`. If neither command works, check your Python installation and PATH, then open a new command prompt.
- If `tkinter` is missing, add Tcl/Tk through the Python installer.
- If Python cannot find `app.py`, extract the entire ZIP and open the folder containing that file.

</details>

GuitarLab opens in the CAGED module. Use **☰** in the upper left to switch modules and **练习设置** in the upper right to adjust the exercise settings.

| CAGED · Study the shape | CAGED · Find the root |
| :---: | :---: |
| ![The root, third and fifth of a C major chord marked on the fretboard](CAGED教学预览.png) | ![A quiz asking where the root falls on the fifth string, with the fretboard markers hidden](界面预览.png) |

## Practice plans (练琴计划)

Choose a 30-minute session from four stages of the [practice roadmap](练琴路线.md) (in Chinese).

1. Technique and rhythm
2. Chord changes and accompaniment
3. Fretboard knowledge and harmony
4. Transcription and improvisation

Each exercise has its own timer. Check off exercises as you finish them, set the built-in metronome to 40–160 BPM, or play an audio example where available.

<p align="center">
  <img src="练琴计划预览.png" width="640" alt="Chord change exercise with fingerings for G, D, Em and C, a countdown timer and a metronome">
</p>

## Training modules (专项训练)

### CAGED and the circle of fifths (CAGED · 五度圆)

Pick a key on the circle of fifths. Switch between the C, A, G, E and D shapes to see where their roots fall, how the shapes connect and which notes make up each chord in the key. **学习图解** shows the full diagram. **开始问答** hides the relevant markers until you answer.

The top line represents the first string (high E). **R**, **3** and **5** mark the root, third and fifth. The example below shows D major, the V chord in G major, and one way to play it on three adjacent strings.

| Chord tones · D, F♯, A | Voicing on strings 3, 2 and 1 · A, D, F♯ |
| :---: | :---: |
| ![The cycle of thirds and all seven diatonic triads in G major](和弦组成音预览.png) | ![A D major triad on the G, B and high E strings](三弦片段预览.png) |

### Intervals (音程关系)

Identify ascending intervals from a perfect unison to a perfect octave. Count both letter names and semitones. C to F♯ and C to G♭ each span six semitones, but the first is an augmented fourth and the second is a diminished fifth.

### Pitch recognition (标准听音)

Each question starts with a C major scale (C4–C5), followed by A4 (440 Hz) twice and then the target note. Identify both the note name and the octave. Choose from three ranges, up to C2–B6. The exercise includes chromatic notes and excludes A4 as a target. [View the pitch exercise](听音练习预览.png)

### Chord recognition (和弦听音)

Chords play in root position without a reference tone. The nine chord types are major, minor, augmented and diminished triads, sus2, sus4, dominant seventh, major seventh and minor seventh.

| Mode | Exercise |
| --- | --- |
| Random quiz (随机抽测) | Select any of the nine chord types. The quiz draws questions and answer choices only from your selection. |
| Fixed root (自选根音) | Choose a root and octave, then distinguish major, minor, augmented and diminished triads by ear. |
| Chord preview (和弦试听) | Play a chord and see its notes. Change the root or octave to compare sounds without keeping score. |

### Key signatures and staff reading (调号 · 五线谱)

Practice reading all 15 major key signatures, spelling major scales and identifying the scale degree of a note on the staff. The introductory course (**调号入门**) starts with a mnemonic for the order of flats and sharps. Each lesson includes a worked example and a randomized quiz. Three correct answers in a row complete the lesson.

| Lesson · Order of flats and sharps | Quiz · Identify the major key |
| :---: | :---: |
| ![Flats in the order B E A D G C F and sharps in the reverse order](五线谱教学预览.png) | ![A treble staff with three sharps and four possible major keys](调号问答预览.png) |

## Shortcuts and progress

In quiz mode, use `1–4` to answer, `Space` to replay audio and `Enter` to move to the next question. GuitarLab saves scores and settings automatically in `%LOCALAPPDATA%\GuitarLab\progress.json`.

### Additional guides in Chinese

[Music theory guide](CAGED与调号学习指南.md) · [User and developer guide](使用与开发指南.md) · [Contributor notes](AGENTS.md)

## Acknowledgments and recommended viewing

Thanks to Ricky Comiskey for sharing the mnemonic used in the introductory key signature lessons. His [video on reading key signatures](https://www.youtube.com/watch?v=oqT6ndWBH9Q) shows how to use the same phrase forwards for flats and backwards for sharps.
