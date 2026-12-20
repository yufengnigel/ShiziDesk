# GlyphSkiff OCR · Languages

[简体中文](#简体中文) · [繁體中文](#繁體中文) · [English](#english) · [日本語](#日本語) · [한국어](#한국어) · [Español](#español) · [Français](#français) · [Deutsch](#deutsch)

![The interface is in English and the selected OCR language is Japanese.](languages.png)

## 简体中文

[安装与启动](../README.zh-CN.md#快速开始)

在侧栏点击带有当前语言和 **OCR** 的按钮。分别选择 **界面语言** 和图片上的 **识别语言**，按需点击 **下载模型**，然后 **保存设置**。界面立即切换。已有文字保持原样，点击 **重新识别** 才会用新模型重读。首次启动按系统语言显示，未匹配时用英语。默认识别中文和英文，其他语种请手动选择。内置报价单示例始终使用中英模型。

## 繁體中文

按一下側邊欄中顯示目前語言和 **OCR** 的按鈕。分別選擇 **介面語言** 和圖片的 **識別語言**，必要時按 **下載模型**，再按 **儲存設定**。如要以新語言讀取已開啟的圖片，請按 **重新識別**。預設可讀取簡體中文和英文，繁體中文請選 **繁體中文**。

## English

[Install on Windows, macOS or Linux](install.md) with 64-bit Python 3.12. Click the language button marked **OCR** in the sidebar. Choose **Interface language** for the menus and **OCR language** for the text in your image. Click **Download model** if prompted, then **Save settings**. Use **Rescan** for an open image. The built-in example always uses Chinese and English. After setup, OCR runs offline.

## 日本語

サイドバーで現在の言語と **OCR** が表示されているボタンを押します。メニューの **表示言語** と画像の **認識言語** を選び、必要に応じて **モデル取得** を押してから **設定を保存** します。開いている画像には **再認識** を使ってください。日本語の文書には認識言語で **日本語** を選びます。

## 한국어

사이드바에서 현재 언어와 **OCR**이 표시된 버튼을 누르세요. **화면 언어**와 이미지에 쓰인 **인식 언어**를 따로 선택할 수 있습니다. 필요한 경우 **모델 다운로드**를 누른 뒤 **설정 저장**을 선택하세요. 열려 있는 이미지는 **다시 인식**을 누르세요. 한국어는 글자가 똑바로 보이도록 이미지를 회전한 뒤 인식하세요.

## Español

Pulsa el botón de la barra lateral que muestra el idioma y **OCR**. Elige el **Idioma de la interfaz** y selecciona el idioma del documento en **Idioma de OCR**. Si aparece **Descargar modelo**, pulsa ese botón y luego **Guardar**. Para volver a leer la imagen abierta, pulsa **Repetir**. Una vez instalado el modelo, el reconocimiento funciona sin conexión.

## Français

Dans la barre latérale, cliquez sur le bouton qui affiche la langue et **OCR**. Choisissez la **Langue de l’interface** puis la langue du document dans **Langue de l’OCR**. Si nécessaire, cliquez sur **Télécharger**, puis sur **Enregistrer**. Pour traiter à nouveau l’image ouverte, cliquez sur **Relire**. La reconnaissance fonctionne hors ligne une fois le modèle installé.

## Deutsch

Klicken Sie in der Seitenleiste auf die Schaltfläche mit der aktuellen Sprache und **OCR**. Wählen Sie die **Anzeigesprache** für die Menüs und die **OCR-Sprache** für das Dokument. Klicken Sie bei Bedarf auf **Modell laden** und dann auf **Speichern**. Mit **Erneut** lesen Sie das geöffnete Bild noch einmal ein. Nach der Installation funktioniert die Texterkennung offline.

## OCR language codes

| Code | Language | Recognition model |
| --- | --- | --- |
| `zh` | 简体中文 + English | PP-OCRv4 · default |
| `zh-Hant` | 繁體中文 | Chinese traditional v3 |
| `en` | English | English v5 |
| `ja` | 日本語 | Japanese v4 |
| `ko` | 한국어 | Korean v5 |
| `es` · `fr` · `de` · `pt` | Español · Français · Deutsch · Português | PP-OCRv6 tiny |
| `it` · `nl` · `pl` · `tr` | Italiano · Nederlands · Polski · Türkçe | PP-OCRv6 tiny |
| `hu` · `id` · `sv` · `cs` | Magyar · Bahasa Indonesia · Svenska · Čeština | PP-OCRv6 tiny |
| `da` · `no` · `fi` · `ro` | Dansk · Norsk · Suomi · Română | PP-OCRv6 tiny |
| `ru` · `uk` · `be` | Русский · Українська · Беларуская | Cyrillic v5 |

### Optional language packs

From the project directory, install specific packs or all six. Languages sharing a model only require one download. The installer checks the SHA-256 digest against the [model manifest](../src/ocr-models.json). Downloads come from ModelScope. Images stay on your computer.

On macOS and Linux use the Python interpreter in `.venv/bin`.

```sh
.venv/bin/python tools/fetch_ocr.py ja ko es
.venv/bin/python tools/fetch_ocr.py all
```

On Windows use PowerShell.

```powershell
.\.venv\Scripts\python.exe tools\fetch_ocr.py ja ko es
.\.venv\Scripts\python.exe tools\fetch_ocr.py all
```

### Offline check

```powershell
.\.venv\Scripts\python.exe tests\ocr_samples.py
```

On macOS and Linux run `.venv/bin/python tests/ocr_samples.py`. Install all six packs first. The optional check uses one rendered line per language. Its reference results use Windows fonts including Microsoft YaHei, Microsoft JhengHei, Yu Gothic and Malgun Gothic. Other fonts can change the output. A match on these samples does not predict accuracy on photos or handwriting. Keep Korean text upright. Local translation is available between Chinese and English with [separate models](models.md).
