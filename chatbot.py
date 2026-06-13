import os
import json
import sys


KB_FILENAME = "kb.json"


class LocalChatBot:
	def __init__(self, kb_path=None):
		self.kb_path = kb_path or os.path.join(os.path.dirname(__file__), KB_FILENAME)
		self.kb = {}
		self._load_kb()

	def _simple_translate_urdu(self, text: str) -> str:
		# Very small rule-based translation for common phrases. Fallback prefixes.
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
		# Capitalize Urdu prefix if nothing changed much
		if any(ur in low for ur in replacements.values()):
			return low
		return "(اردو) " + text

	def _load_kb(self):
		if os.path.exists(self.kb_path):
			try:
				with open(self.kb_path, "r", encoding="utf-8") as f:
					data = json.load(f)
			except Exception:
				data = {}
		else:
			data = {}

		# If kb empty, set default bilingual KB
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

		# normalize KB: ensure each value is a dict with 'en' and 'ur'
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
			return {"en": "Please ask a question.", "ur": "براہِ کرم ایک سوال پوچھیں۔"}

		ql = q.lower()

		# Exact match
		for k, v in self.kb.items():
			if k.lower() == ql:
				return v

		# Substring match in questions
		for k, v in self.kb.items():
			if ql in k.lower():
				return v

		# Keyword-based simple heuristics for landlord/farmer topics
		keywords = {
			"rent": {"en": "As a landlord, you should have clear terms and a written agreement for rent collection.", "ur": "مالک کے طور پر کرایہ جمع کرنے کے لیے واضح شرائط اور تحریری معاہدہ رکھیں۔"},
			"tenant": {"en": "Tenants should be treated fairly; keep records and communicate clearly about responsibilities.", "ur": "کرایہ داروں کے ساتھ انصاف کریں؛ ذمہ داریوں کے بارے میں ریکارڈ رکھیں اور واضح بات چیت کریں۔"},
			"crop": {"en": "Crop choice depends on season, soil, and water availability. Rotate crops to keep soil healthy.", "ur": "فصل کا انتخاب موسم، مٹی اور پانی کی دستیابی پر منحصر ہے۔ مٹی کی صحت کے لیے فصلوں کی تبدیلی کریں۔"},
			"harvest": {"en": "Harvest at the right maturity, dry crops properly, and store them safely to avoid losses.", "ur": "صحیح پختگی پر فصل کاٹیں، مناسب طریقے سے خشک کریں اور نقصان سے بچانے کے لیے محفوظ رکھیں۔"},
			"irrig": {"en": "Efficient irrigation saves water: consider drip or timed watering and avoid overwatering.", "ur": "مؤثر آبپاشی پانی بچاتی ہے: ڈرپ یا مقررہ وقت کی آبپاشی پر غور کریں اور زیادہ پانی دینے سے بچیں۔"},
			"fertil": {"en": "Use soil tests to guide fertilizer use; organic matter improves soil structure and fertility.", "ur": "کھاد کے استعمال کے لیے مٹی کے ٹیسٹ استعمال کریں؛ حیاتیاتی مادہ مٹی کی ساخت اور زرخیزی بہتر کرتا ہے۔"},
			"land": {"en": "Manage land with boundaries in writing, keep maps, and maintain good records for tenants and crops.", "ur": "زمین کا تحریری طور پر حد بندی کے ساتھ انتظام کریں، نقشے رکھیں، اور کرایہ داروں اور فصلوں کے ریکارڈ رکھیں۔"}
		}
		for kw, resp in keywords.items():
			if kw in ql:
				return resp

		# Fallback answer and guidance for teaching the bot
		return {"en": "I can answer questions about landlord and farming topics. If I don't know, teach me by typing 'add'. Type 'help' for commands.", "ur": "میں مالکِ زمین اور زراعت کے موضوعات کے بارے میں سوالات کے جواب دے سکتا/سکتی ہوں۔ اگر میں نہیں جانتا تو 'add' ٹائپ کر کے مجھے سکھائیں۔ 'help' دیکھیں۔"}


def print_help():
	print("Commands:")
	print("  help       - show this help")
	print("  list       - list known questions")
	print("  add        - add a question and answers (EN and optional UR) to the KB")
	print("  exit/quit  - exit the chatbot")
	print("")
	print("Note: Bot replies in both English and Urdu. براہِ کرم ایک وقت میں ایک سوال پوچھیں۔")


def main():
	bot = LocalChatBot()
	print("Local landlord/farmer chatbot — offline (no API). Type 'help' for commands.")

	while True:
		try:
			user = input("You: ")
		except (EOFError, KeyboardInterrupt):
			print("\nGoodbye.")
			break

		# If user asks multiple questions at once, ask them to ask one by one
		def is_multiple_questions(s: str) -> bool:
			if not s or s.strip() == "":
				return False
			count_q = s.count('?') + s.count('؟')
			# naive split by ' and ' or commas if questions seem many
			if count_q > 1:
				return True
			# multiple clauses separated by ' and ' in English or 'اور' in Urdu
			if ' and ' in s.lower() or ' اور ' in s:
				# treat as multiple if contains a question word as well
				if any(w in s.lower() for w in ('what', 'how', 'why', 'when', 'where', 'who')) or any(ch in s for ch in ('؟', '?')):
					return True
			return False

		if is_multiple_questions(user):
			print("Bot (EN): Please ask one question at a time.")
			print("Bot (UR): براہِ کرم ایک وقت میں ایک سوال پوچھیں۔")
			continue

		cmd = user.strip().lower()
		if cmd in ("exit", "quit"):
			print("Goodbye.")
			break
		if cmd == "help":
			print_help()
			continue
		if cmd == "list":
			qs = bot.list_questions()
			if not qs:
				print("No knowledge yet.")
			else:
				for i, q in enumerate(qs, 1):
					print(f"{i}. {q}")
			continue
		if cmd == "add":
			q = input("Enter question (English or Urdu): ")
			en = input("Enter answer in English: ")
			ur = input("Enter answer in Urdu (optional): ")
			if q and en:
				bot.add_qa(q, en, ur)
				print("Saved in both languages.")
			else:
				print("Question and English answer cannot be empty.")
			continue

		# Otherwise answer
		resp = bot.get_response(user)
		print("Bot (EN):", resp.get("en") if isinstance(resp, dict) else resp)
		print("Bot (UR):", resp.get("ur") if isinstance(resp, dict) else bot._simple_translate_urdu(str(resp)))


if __name__ == "__main__":
	main()

