# PDF Leftover English Check

Written guide: [How to Find Untranslated English in PDF Images and Outlined Text](https://www.linguist-coder.com/2026/12/find-untranslated-english-pdf-images.html)

This Python script uses OCR to flag possible untranslated English in a translated PDF, including text in pictures and text converted to outlines. It draws red boxes around lines made up mostly of Latin letters. Use it for translations into languages that don't use the Latin alphabet, such as Hindi, Arabic, or Japanese.

![Sample Hindi page with red boxes around five lines](sample-marked.png)

## Set up the script

I tested it on Windows 11 with Python 3.12. You don't need a graphics card.

1. Create a new folder.
2. Download `find_latin_text.py`, `demo-hi.pdf`, and `keep.txt` from the [latest release](https://github.com/linguist-coder/pdf-leftover-english-check/releases/latest) and save them in that folder. The files are listed under Assets.
3. Open the folder in File Explorer, type `powershell` in the address bar, and press Enter. Run the commands below in that window, one at a time.

Check that Python 3.12 is installed. If it isn't, get it from [python.org](https://www.python.org/downloads/).

```powershell
py -3.12 --version
```

Create a virtual environment and install the packages. They go into a `venv` folder inside your new folder.

```powershell
py -3.12 -m venv venv
```

```powershell
.\venv\Scripts\python.exe -m pip install torch==2.14.0 transformers==5.22.2 safetensors==0.8.0 numpy==2.2.6 pillow==12.3.0 opencv-python-headless==5.0.0.93 pypdfium2==5.16.0
```

The first run of the script also downloads two model files (about 125 MB) from [OpenOCRv2](https://huggingface.co/Yesianrohn/OpenOCRv2) on Hugging Face. The OCR runs on your computer, and your pages are not uploaded.

The model comes with its own Python code, and `trust_remote_code=True` in the script allows that code to run. The script always loads the same revision of the model and its code.

## Try the sample page

```powershell
.\venv\Scripts\python.exe find_latin_text.py demo-hi.pdf
```

You may see warnings from Hugging Face and progress bars. At the end, the script prints the number of marked lines and the path of the CSV file.

Open `demo-hi_latin\page_001.png`. It should have five red boxes, like the picture above. Three are English that should have been translated: "Power button", "Battery level", and "Do not cover the vents". The other two are a line with a web address and a logo, which should stay as they are.

The same folder has `latin.csv`, with the page number, OCR score, text, and position of each marked line.

`keep.txt` lists the web address and the logo. Run the script again with that list:

```powershell
.\venv\Scripts\python.exe find_latin_text.py demo-hi.pdf --ignore keep.txt
```

Now open `demo-hi_latin_2\page_001.png`. Only the three English lines should be marked. Each run writes a new folder, so earlier results stay where they are.

This repository also has a corrected version of the page, [demo-hi-fixed.pdf](demo-hi-fixed.pdf). With `--ignore keep.txt`, the script marked nothing on it.

## Check your own PDF

Copy your PDF into the same folder and put its name in place of `demo-hi.pdf`. If the name contains spaces, put it in double quotes, like `"User Manual.pdf"`. PNG and JPEG files work too. Your original file is not changed.

To skip names, web addresses, and model numbers that should stay, replace the lines in `keep.txt` with your own, one per line, and save it as UTF-8.

| Option | Default | Description |
|---|---|---|
| `--ignore FILE` | none | Text file with the names to skip |
| `--min-score` | 0.8 | Skips lines with a lower OCR score. Takes a value from 0 to 1. A higher value can hide real English |
| `--dpi` | 200 | Resolution used to turn PDF pages into images |

## How it decides

The script skips lines with an OCR score below 0.8. It marks a remaining line if at least two of its letters are Latin and they make up at least 60% of all its letters. Digits and punctuation don't count, so `12 mm` is marked too.

It takes the names in your list out of each line before it counts. If `Linguist Coder` is on the list, `Linguist Coder Start` is still marked because `Start` remains. Capitalization and extra spaces don't matter. `AB-123` does not match `AB-1234`. If a name is still marked, look in `latin.csv` to see how the OCR spelled it.

## Limits

A page with no marks can still have untranslated text on it.

- It doesn't work between two languages that both use the Latin alphabet, such as English and German.
- The OCR can read Russian words and Greek headings as Latin text, sometimes with a high score.
- It can miss English inside a translated sentence, and it may mark only parts of text set on a curve.
- A line with a single Latin letter, such as a callout "A", is never marked.
- Very small type on large posters can be missed. On an A0 page, raising `--dpi` didn't help. Cutting the page into eight images did.
- Not tested: long real documents, PDFs exported from InDesign, scanned paper, photos of real signs or labels, vertical Japanese, Traditional Chinese, Tibetan, macOS, and computers with a GPU.

The written guide has the test results for 14 languages.

## Custom scripts

Need a script for your own translation or DTP task? See [Work with me](https://www.linguist-coder.com/work-with-me.html).

## License

MIT. See [LICENSE](LICENSE). The OCR model is a separate download under Apache 2.0.
