/**
 * All Hindi UI strings.
 * Keys are used throughout the app; NO inline text in components.
 * To add a language: create hi_roman.ts with the same keys.
 */
export const hi = {
  // ---- App identity ----
  app_name: "वारिस वाणी",
  app_tagline: "बोलकर बताइए, वारिसों की सूची तैयार होगी",

  // ---- Welcome / consent screen ----
  welcome_title: "वारिस वाणी",
  welcome_subtitle: "बोलकर बताइए, वारिसों की सूची तैयार होगी।",
  welcome_body:
    "परिवार के बारे में अपनी भाषा में बोलकर बताइए। हम वारिसों की सूची तैयार करेंगे।",
  scope_note:
    "अभी यह सिर्फ़ हिंदू परिवारों के लिए है — पुरुष का देहांत, कोई वसीयत नहीं। यह तैयारी के लिए है, क़ानूनी सलाह नहीं।",
  consent_title: "आपकी सहमति",
  consent_body:
    "आपकी जानकारी केवल वारिसों की सूची बनाने के लिए उपयोग होगी और 24 घंटे में अपने-आप हट जाएगी।",
  consent_btn: "हाँ, शुरू करें",
  consent_given: "✓ सहमति दी गई",

  // ---- Setup screen ----
  setup_title: "कौन बोल रहे हैं?",
  setup_speaker_patni: "पत्नी",
  setup_speaker_beta_beti: "बेटा / बेटी",
  setup_speaker_anya: "अन्य",
  setup_deceased_name: "मृतक का नाम बोलिए या लिखिए",
  setup_deceased_placeholder: "नाम यहाँ लिखें",
  setup_next: "आगे बढ़ें",

  // ---- Narrate screen ----
  narrate_title: "परिवार के बारे में बताइए",
  narrate_hint: "बेटों के नाम, बेटी की शादी, माँ हैं या नहीं — सब बताइए",
  narrate_sample_btn: "नमूना सुनाइए",
  narrate_type_btn: "टाइप करें",

  // ---- Voice states ----
  mic_idle: "बोलिए",
  mic_listening: "सुन रहे हैं…",
  mic_processing: "समझ रहे हैं…",
  mic_speaking: "सुनिए…",
  mic_tap_to_stop: "रोकने के लिए दबाएँ",
  mic_aria_start: "माइक शुरू करें",
  mic_aria_stop: "माइक बंद करें",

  // ---- Review screen ----
  review_title: "परिवार की जाँच करें",
  review_readback_label: "परिवार की जानकारी",
  ask_correct: "क्या यह सही है? कुछ बदलना है?",
  btn_change: "हाँ, बदलना है",
  btn_ok: "ठीक है",
  replay_btn: "दोबारा सुनें",

  // ---- Question screen ----
  question_title: "एक सवाल है",

  // ---- Documents screen ----
  docs_title: "दस्तावेज़",
  docs_tab_heirs: "वारिस सूची",
  docs_tab_checklist: "कागज़ात",
  docs_tab_affidavit: "शपथ पत्र",
  docs_print: "प्रिंट करें",
  docs_delete: "मेरी जानकारी हटा दो",

  // ---- Escalation ----
  escalation_title: "यह मामला जटिल है",
  escalation_body:
    "इस मामले में ऑपरेटर या वकील से सलाह लेना ज़रूरी है।",
  escalation_print: "जो बताया है, वह प्रिंट करें",

  // ---- Banners ----
  demo_mode_banner:
    "डेमो मोड: AI उपलब्ध नहीं। ब्राउज़र और नमूना पार्सर से चल रहा है।",
  key_not_set: "AI कुंजी सेट नहीं है। डेमो मोड चालू है।",
  llm_active_banner: "AI सेवा का उपयोग हो रहा है।",
  verify_banner:
    "⚠ यह प्रारूप है। ऑपरेटर या वकील से जाँच करवाएँ। यह क़ानूनी सलाह नहीं है।",
  retention_notice: "आपकी जानकारी 24 घंटे में अपने-आप हट जाएगी।",
  browser_stt_notice:
    "आपकी आवाज़ आपके ब्राउज़र की सेवा से टेक्स्ट में बदली जाती है।",
  not_legal_advice: "यह क़ानूनी सलाह नहीं है। तैयारी के लिए है।",

  // ---- Errors ----
  unclear: "आवाज़ साफ़ नहीं आई, कृपया दोबारा बोलिए।",
  mic_permission_denied:
    "माइक की अनुमति नहीं मिली। ब्राउज़र सेटिंग में माइक चालू करें या टाइप करें।",
  browser_no_stt:
    "यह ब्राउज़र आवाज़ नहीं पहचानता। Chrome या Edge उपयोग करें, या टाइप करें।",
  three_failed_attempts:
    "तीन बार साफ़ नहीं सुना। कृपया टाइप करें या ऑपरेटर से मदद लें।",
  network_error: "नेटवर्क की समस्या है। दोबारा कोशिश करें।",
  server_error: "सर्वर में समस्या है। कृपया थोड़ी देर बाद कोशिश करें।",
  case_not_found: "यह मामला नहीं मिला।",
  audio_too_long: "आवाज़ बहुत लंबी है। कृपया थोड़ा-थोड़ा करके बताइए।",
  rate_limited: "बहुत अधिक अनुरोध हो गए। थोड़ी देर बाद कोशिश करें।",

  // ---- Type-instead fallback ----
  type_instead: "टाइप करें",
  type_placeholder: "यहाँ परिवार के बारे में लिखिए…",
  type_submit: "भेजें",

  // ---- Sample picker ----
  sample_picker_title: "नमूना चुनें",
  sample_speaker_patni: "पत्नी की ओर से",
  sample_speaker_beta_beti: "बेटे/बेटी की ओर से",
  sample_speaker_anya: "अन्य",

  // ---- Heir table ----
  heir_name: "नाम",
  heir_relation: "रिश्ता",
  heir_alive: "जीवित",
  heir_class: "वारिस श्रेणी",
  heir_class_i: "पहली श्रेणी",
  heir_class_ii: "दूसरी श्रेणी",
  heir_class_other: "अन्य",
  heir_class_unknown: "अज्ञात",
  heir_alive_yes: "हाँ",
  heir_alive_no: "नहीं",
  heir_alive_unknown: "पता नहीं",
  heir_flagged: "जाँच ज़रूरी",
  shares_indicative: "अनुमानित हिस्सा (केवल संकेत)",
  shares_note: "यह केवल संकेत है। असली हिस्सा वकील से जानें।",

  // ---- Checklist ----
  checklist_title: "ज़रूरी कागज़ात",
  checklist_always: "हमेशा चाहिए",
  checklist_per_heir: "हर वारिस के लिए",
  checklist_flagged: "ऑपरेटर जाँच करे",

  // ---- Affidavit ----
  affidavit_title: "शपथ पत्र (प्रारूप)",
  affidavit_note: "यह प्रारूप है। ऑपरेटर/अधिवक्ता द्वारा सत्यापन आवश्यक है।",

  // ---- Undo ----
  undo_btn: "पिछला बदलाव वापस लें",
  undo_success: "बदलाव वापस हो गया।",
} as const;

export type HiKey = keyof typeof hi;
