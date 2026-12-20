export const names = {
  zh: '简体中文',
  'zh-Hant': '繁體中文',
  en: 'English',
  ja: '日本語',
  ko: '한국어',
  es: 'Español',
  fr: 'Français',
  de: 'Deutsch',
}
const rows = {
  local: '本机识别|本機辨識|On-device OCR|端末内で認識|기기 내 인식|OCR local|OCR local|Lokale OCR',
  title:
    '图片转文字|圖片轉文字|Image to text|画像から文字へ|이미지에서 텍스트 추출|Imagen a texto|Image en texte|Bild zu Text',
  lang: '识别语言|辨識語言|Text language|認識言語|인식 언어|Idioma del texto|Langue du texte|Textsprache',
  ui: '界面语言|介面語言|Interface language|表示言語|화면 언어|Idioma de la interfaz|Langue de l’interface|Anzeigesprache',
  drop: '把图片拖到这里|將圖片拖到這裡|Drop an image here|画像をドロップ|이미지를 여기에 놓으세요|Arrastra una imagen aquí|Déposez une image ici|Bild hier ablegen',
  mobile:
    '选择一张图片|選擇一張圖片|Choose an image|画像を選ぶ|이미지 선택|Elige una imagen|Choisissez une image|Bild auswählen',
  open: '选择图片|選擇圖片|Choose image|画像を選ぶ|이미지 선택|Elegir imagen|Choisir une image|Bild auswählen',
  gallery: '相册|相簿|Gallery|アルバム|갤러리|Galería|Galerie|Galerie',
  camera: '拍照|拍照|Camera|撮影|카메라|Cámara|Appareil photo|Kamera',
  paste:
    '粘贴图片|貼上圖片|Paste image|画像を貼り付け|붙여넣기|Pegar imagen|Coller l’image|Bild einfügen',
  examples:
    '试试示例|試試範例|Try an example|サンプルを試す|예시 사용|Prueba un ejemplo|Essayer un exemple|Beispiele',
  sample1: '会议便签|會議便條|Meeting note|会議メモ|회의 메모|Nota de reunión|Réunion|Besprechung',
  sample2:
    '购物清单|購物清單|Shopping list|買い物リスト|쇼핑 목록|Lista de compras|Liste de courses|Einkaufsliste',
  sample3: '书页摘录|書頁摘錄|Book excerpt|本の一節|책 발췌|Fragmento|Extrait de livre|Buchauszug',
  private:
    '图片和文字留在当前设备|圖片與文字留在目前裝置|Images and text stay on this device|画像と文字は端末内で処理されます|이미지와 텍스트는 기기 내에서 처리됩니다|Las imágenes y el texto se quedan en este dispositivo|Les images et le texte restent sur cet appareil|Bilder und Texte bleiben auf diesem Gerät',
  licenseError:
    '无法读取许可文件。|無法讀取授權檔案。|Could not load licenses.|ライセンスを読み込めませんでした。|라이선스를 불러올 수 없습니다.|No se pudieron cargar las licencias.|Impossible de charger les licences.|Lizenzen konnten nicht geladen werden.',
  retryLicenses: '重试|重試|Retry|再試行|다시 시도|Reintentar|Réessayer|Erneut versuchen',
  notices: '开源许可|開源授權|Licenses|ライセンス|라이선스|Licencias|Licences|Lizenzen',
  original: '原图|原圖|Source|原画像|원본|Original|Original|Original',
  result: '识别结果|辨識結果|Text|認識結果|인식 결과|Resultado|Résultat|Ergebnis',
  replace: '换一张|換一張|Replace|変更|바꾸기|Cambiar|Remplacer|Ersetzen',
  reset: '重新开始|重新開始|Start over|リセット|처음으로|Reiniciar|Recommencer|Neu starten',
  rotate:
    '顺时针旋转|順時針旋轉|Rotate right|右に回転|오른쪽 회전|Girar a la derecha|Pivoter à droite|Rechts drehen',
  mark: '标出文字|標示文字|Show text boxes|文字枠を表示|텍스트 영역 표시|Marcar texto|Encadrer le texte|Text markieren',
  again: '重新识别|重新辨識|Read again|再認識|다시 인식|Reintentar|Relancer|Erneut lesen',
  loading:
    '正在加载识别模型…|正在載入辨識模型…|Loading OCR models…|モデルを読み込み中…|모델 불러오는 중…|Cargando modelos…|Chargement des modèles…|Modelle werden geladen…',
  detecting:
    '正在定位文字…|正在定位文字…|Finding text…|文字を検出中…|텍스트 찾는 중…|Buscando texto…|Recherche du texte…|Text wird gesucht…',
  reading: '正在识别|正在辨識|Reading|認識中|인식 중|Leyendo|Lecture|Erkennung',
  copy: '复制文字|複製文字|Copy text|コピー|복사|Copiar texto|Copier le texte|Text kopieren',
  copied: '已复制|已複製|Copied|コピー済み|복사됨|Copiado|Copié|Kopiert',
  save: '导出 TXT|匯出 TXT|Save TXT|TXT 保存|TXT 저장|Guardar TXT|Exporter TXT|TXT speichern',
  merge: '合并行|合併行|Join lines|改行を除去|줄 합치기|Unir líneas|Joindre les lignes|Zeilen verbinden',
  undo: '撤销合并|復原合併|Undo join|元に戻す|실행 취소|Deshacer|Annuler|Rückgängig',
  chars: '字|字|chars|文字|자|caracteres|caractères|Zeichen',
  empty:
    '未找到文字，可旋转图片或更换识别语言。|找不到文字，請旋轉圖片或切換語言。|No text found. Rotate the image or change the text language.|文字が見つかりません。回転や言語変更をお試しください。|텍스트가 없습니다. 회전하거나 언어를 바꿔 보세요.|Sin texto. Gira la imagen o cambia el idioma.|Aucun texte. Faites pivoter l’image ou changez de langue.|Kein Text. Bild drehen oder Sprache wechseln.',
  loadError:
    '无法加载模型。请检查网络或更新浏览器后重试。|無法載入模型，請檢查網路或更新瀏覽器。|Cannot load the model. Check the connection or update your browser.|モデルを読み込めません。接続とブラウザを確認してください。|모델을 불러올 수 없습니다. 연결이나 브라우저를 확인하세요.|No se pudo cargar el modelo. Comprueba la conexión o el navegador.|Chargement impossible. Vérifiez le réseau ou le navigateur.|Modell lädt nicht. Verbindung oder Browser prüfen.',
  readError:
    '识别失败，请换用较小的清晰图片。|辨識失敗，請改用較小的清晰圖片。|Try a smaller, clearer image.|小さく鮮明な画像でお試しください。|더 작고 선명한 이미지를 사용하세요.|Prueba con una imagen más pequeña y clara.|Essayez une image plus petite et plus nette.|Kleineres, schärferes Bild wählen.',
  badFile:
    '请选择一张 20 MB 以内的有效图片。|請選擇 20 MB 以內的有效圖片。|Choose a valid image up to 20 MB.|20 MB 以下の画像を選択してください。|20 MB 이하의 이미지를 선택하세요.|Elige una imagen válida de hasta 20 MB.|Choisissez une image de 20 Mo maximum.|Gültiges Bild bis 20 MB auswählen.',
  noPaste:
    '未读到图片，请复制图片后按 Ctrl / ⌘ + V。|未讀到圖片，請複製圖片後按 Ctrl / ⌘ + V。|Copy an image and press Ctrl / ⌘ + V.|画像をコピーして Ctrl / ⌘ + V を押してください。|이미지를 복사하고 Ctrl / ⌘ + V를 누르세요.|Copia una imagen y pulsa Ctrl / ⌘ + V.|Copiez une image et appuyez sur Ctrl / ⌘ + V.|Bild kopieren und Ctrl / ⌘ + V drücken.',
  captureError:
    '无法截取此页面，可粘贴截图识别。|無法擷取此頁面，可貼上截圖。|Cannot capture this page. Paste a screenshot instead.|このページは撮影できません。画像を貼り付けてください。|페이지를 캡처할 수 없습니다. 스크린샷을 붙여넣으세요.|Pega una captura de pantalla de esta página.|Capture impossible. Collez une capture d’écran.|Aufnahme nicht möglich. Bildschirmfoto einfügen.',
  limited:
    '仅处理前 240 个文字区域，请分段识别。|僅處理前 240 個文字區域。|First 240 regions only. Split the image to continue.|最初の240領域のみです。|처음 240개 영역만 처리됩니다.|Solo las primeras 240 zonas.|Limite de 240 zones.|Nur die ersten 240 Bereiche.',
  failed:
    '操作未完成，请重试。|操作未完成，請重試。|Action failed. Try again.|もう一度お試しください。|다시 시도하세요.|Inténtalo de nuevo.|Réessayez.|Bitte erneut versuchen.',
  downloads: '下载|下載|Downloads|ダウンロード|다운로드|Descargas|Télécharger|Downloads',
}
export function readPreference(key) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}
export function writePreference(key, value) {
  try {
    localStorage.setItem(key, value)
  } catch {
    /* Private browsing may disable storage. */
  }
}
export function locale() {
  const lang = navigator.language
  const saved = readPreference('shizi-ui')
  if (Object.hasOwn(names, saved)) return saved
  if (/^zh-(TW|HK|Hant|MO)/i.test(lang)) return 'zh-Hant'
  return Object.hasOwn(names, lang.split('-')[0]) ? lang.split('-')[0] : 'en'
}
export function translate(ui) {
  const i = Object.keys(names).indexOf(ui)
  return (key) => rows[key]?.split('|')[i] || ''
}
