from flask import Flask, render_template, request, jsonify
import os
import json
import re

app = Flask(__name__)

KB_FILENAME = "kb.json"

class LocalChatBot:
    def __init__(self, kb_path=None):
        self.kb_path = kb_path or os.path.join(os.path.dirname(__file__), KB_FILENAME)
        self.kb = {}
        self._load_kb()

    def _simple_translate_urdu(self, text: str) -> str:
        replacements = {
            "father": "میرے والد",
            "landlord": "مالک زمین",
            "farmer": "کسان",
            "manage": "انتظام کرتے ہیں",
            "land": "زمین",
            "rent": "کرایہ",
            "tenant": "کرایہ دار",
            "crop": "فصل",
            "soil": "مٹی",
            "harvest": "فصل کی کٹائی",
            "irrig": "آبپاشی",
            "fertil": "کھاد",
            "prepare": "تیار کریں",
            "collect": "جمع کریں",
        }
        low = text.lower()
        for en, ur in replacements.items():
            low = low.replace(en, ur)
        if any(ur in low for ur in replacements.values()):
            return low
        return "(اردو) " + text

    def _detect_language(self, text: str) -> str:
        """
        Detect language: 'en' (English), 'ur' (Urdu), or 'mixed' (both/Hinglish)
        Returns: 'en', 'ur', or 'mixed'
        """
        # Urdu script detection
        urdu_chars = re.findall(r'[\u0600-\u06FF]', text)
        urdu_ratio = len(urdu_chars) / len(text) if text else 0
        
        # Hinglish/Roman Urdu patterns
        hinglish_patterns = [
            r'\b(ke|ka|ki|ko|ya|yeh|kya|baare|mein|do|kro|kr|hain|ho|hai|ne|wala|tha|the|hun)\b',
            r'\b(bhaat|ghar|acha|aurat|mard|ladka|ladki|beta|betia)\b'
        ]
        
        hinglish_count = 0
        for pattern in hinglish_patterns:
            hinglish_count += len(re.findall(pattern, text.lower()))
        
        english_letters = len(re.findall(r'[a-zA-Z]', text))
        
        # Decision logic
        if urdu_ratio > 0.3:  # Significant Urdu script detected
            return 'ur'
        elif hinglish_count > 2 and english_letters > 10:  # Hinglish detected
            return 'mixed'
        elif english_letters > len(text) * 0.5:  # Mostly English
            return 'en'
        else:
            return 'mixed'

    def _load_kb(self):
        if os.path.exists(self.kb_path):
            try:
                with open(self.kb_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                data = {}
        else:
            data = {}

        if not data:
            data = {
                "What does your father do?": {
                    "en": "My father is a landlord and a farmer. He manages land, rents plots to tenants, and cultivates crops.",
                    "ur": "میرا والد مالکِ زمین اور ایک کسان ہے۔ وہ زمین کا انتظام کرتے ہیں، کرایہ داروں کو پلاٹس دیتے ہیں، اور فصلیں اُگاتے ہیں۔"
                },
                "How to prepare soil?": {
                    "en": "Prepare soil by plowing, removing weeds, adding compost or manure, and leveling the field before sowing.",
                    "ur": "بونے سے پہلے مٹی کو جوتیں، گھاس نکالیں، کھاد یا کمپوسٹ ڈالیں، اور زمین ہموار کریں۔"
                },
                "How to collect rent?": {
                    "en": "Set clear rental agreements, keep written records, and collect rent on agreed dates while maintaining respectful communication with tenants.",
                    "ur": "صاف کرایہ داری معاہدے بنائیں، تحریری ریکارڈ رکھیں، اور متفقہ تاریخوں پر باعزت گفتگو کے ساتھ کرایہ وصول کریں۔"
                }
            }
            self.kb = data
            self._save_kb()
            return

        normalized = {}
        for k, v in data.items():
            if isinstance(v, str):
                en = v
                ur = self._simple_translate_urdu(v)
                normalized[k] = {"en": en, "ur": ur}
            elif isinstance(v, dict):
                en = v.get("en") or v.get("EN") or ""
                ur = v.get("ur") or v.get("UR") or self._simple_translate_urdu(en)
                normalized[k] = {"en": en, "ur": ur}
            else:
                en = str(v)
                normalized[k] = {"en": en, "ur": self._simple_translate_urdu(en)}
        self.kb = normalized

    def _save_kb(self):
        try:
            with open(self.kb_path, "w", encoding="utf-8") as f:
                json.dump(self.kb, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def add_qa(self, question: str, answer_en: str, answer_ur: str = None):
        q = question.strip()
        if not answer_ur:
            answer_ur = self._simple_translate_urdu(answer_en)
        self.kb[q] = {"en": answer_en.strip(), "ur": answer_ur.strip()}
        self._save_kb()

    def list_questions(self):
        return list(self.kb.keys())

    def get_response(self, question: str) -> dict:
        q = question.strip()
        if not q:
            return {"response": "Please ask a question.", "lang_detected": "en"}

        lang_detected = self._detect_language(q)
        ql = q.lower()

        # Find matching answer
        answer = None
        for k, v in self.kb.items():
            if k.lower() == ql:
                answer = v
                break

        if not answer:
            for k, v in self.kb.items():
                if ql in k.lower():
                    answer = v
                    break

        if not answer:
            # Check keywords
            keywords = {
                "rent": {"en": "As a landlord, you should have clear terms and a written agreement for rent collection."},
                "tenant": {"en": "Tenants should be treated fairly; keep records and communicate clearly about responsibilities."},
                "crop": {"en": "Crop choice depends on season, soil, and water availability. Rotate crops to keep soil healthy."},
                "harvest": {"en": "Harvest at the right maturity, dry crops properly, and store them safely to avoid losses."},
                "irrig": {"en": "Efficient irrigation saves water: consider drip or timed watering and avoid overwatering."},
                "fertil": {"en": "Use soil tests to guide fertilizer use; organic matter improves soil structure and fertility."},
                "land": {"en": "Manage land with boundaries in writing, keep maps, and maintain good records for tenants and crops."}
            }
            for kw, resp in keywords.items():
                if kw in ql:
                    answer = resp
                    break

        if not answer:
            answer = {"en": "I can answer questions about landlord and farming topics. Ask one question at a time."}

        # Return ONLY the detected language response
        response_text = answer.get(lang_detected) or answer.get("en") or list(answer.values())[0]
        return {"response": response_text, "lang_detected": lang_detected}


bot = LocalChatBot()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ask', methods=['POST'])
def ask():
    data = request.json
    question = data.get('question', '').strip()
    
    if not question:
        return jsonify({"error": "Please ask a question."})
    
    # Check for multiple questions
    count_q = question.count('?') + question.count('؟')
    if count_q > 1 or (' and ' in question.lower()) or (' اور ' in question):
        return jsonify({
            "en": "Please ask one question at a time.",
            "ur": "براہِ کرم ایک وقت میں ایک سوال پوچھیں۔"
        })
    
    response = bot.get_response(question)
    return jsonify(response)

@app.route('/list_questions', methods=['GET'])
def list_questions():
    questions = bot.list_questions()
    return jsonify({"questions": questions})

@app.route('/add_qa', methods=['POST'])
def add_qa():
    data = request.json
    question = data.get('question', '').strip()
    answer_en = data.get('answer_en', '').strip()
    answer_ur = data.get('answer_ur', '').strip()
    
    if not question or not answer_en:
        return jsonify({"error": "Question and English answer are required."})
    
    bot.add_qa(question, answer_en, answer_ur if answer_ur else None)
    return jsonify({"success": True, "message": "Saved!"})

if __name__ == '__main__':
    print("Starting web chatbot at http://localhost:5000")
    app.run(debug=True, host='127.0.0.1', port=5000)
