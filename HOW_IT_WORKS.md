# Yeh project kaise kaam karta hai

## Poora raasta
PDF → pages → chunks → vectors → search → best 5 chunks → jawab → code ka check → app

## Har file ka kaam
| File | Kaam |
|---|---|
| `config.py` | Sari settings aur key parhne ka function |
| `pdf_reader.py` | PDF ka har page parhta hai: text, heading, table |
| `pdf_columns.py` | Do-column page ko sahi tarteeb mein parhta hai |
| `pdf_tables.py` | Tables nikalta hai, aur saal har row mein likhta hai |
| `read_documents.py` | Sari PDFs parh kar `data/pages.json` banata hai |
| `chunker.py` | Pages ko chhote tukron (chunks) mein baantta hai |
| `split_documents.py` | Sab chunks `data/chunks.json` mein rakhta hai |
| `llm.py` | Sirf yahi file Gemini se baat karti hai |
| `embeddings.py` | Text ko vectors mein badalta hai aur unhein save rakhta hai |
| `prompts.py` | AI ko di jane wali hidayat |
| `search.py` | Teen search versions aur document filter |
| `answer.py` | Jawab likhwata hai aur sources check karta hai |
| `ask.py`, `compare_search.py` | Terminal se try karne ke liye |
| `run_eval.py` | Accuracy test, jo ruk jaye to wahin se chalta hai |
| `save_answers.py` | Har PDF ke suggested sawalon ke jawab save karta hai |
| `suggested_questions.json` | Har PDF ke suggested sawal |
| `app.py` | Web page |
| `look.py`, `design/` | Retro design aur PDF animations (sirf HTML aur CSS) |
| `index.html` | Live demo: yehi Python files visitor ke browser mein chalti hain (stlite) |
| `make_wheels.py`, `wheels/` | Live demo ke liye teen packages |
| `browser/pypdfium2.py` | Live demo mein us package ki khali jagah bharta hai jo browser mein nahi chalta |
| `tests/` | Automatic tests |

## Bare faisle aur wajah
- **LangChain nahi:** har qadam apne code mein nazar aata hai aur samjhaya ja sakta hai.
- **Vector database nahi:** sirf 264 chunks hain, NumPy kaafi hai.
- **Chunk ek hi page ka hota hai:** is liye page number hamesha pakka hai.
- **Hybrid search:** meaning search matlab samajhti hai, BM25 exact naam aur numbers pakarta hai.
- **Source code mein check hota hai:** AI passage number deta hai, page hamare data se aata hai.
- **Upload disk par save nahi hota:** woh sirf us visitor ke session mein rehta hai.

## Interview ke 15 sawal
1. **RAG kya hai?** Pehle documents se mutaliqa hissa dhoondna, phir AI se sirf usi par jawab likhwana.
2. **Seedha poori PDF AI ko kyun nahi dete?** 191 pages har sawal par bhejna mehnga aur slow hai, aur source batana mushkil.
3. **Chunk kya hai?** Text ka chhota tukra, yahan aam tor par 500 alfaaz tak. Bari table is se lambi ho sakti hai, kyun ke table kaati nahi jati.
4. **Overlap kyun?** Taake do chunks ki sarhad par baat adhoori na rahe. Yahan 40 alfaaz hai.
5. **Embedding kya hai?** Text ke matlab ko 768 numbers mein likhna.
6. **Cosine similarity kya hai?** Do vectors ki simt kitni milti hai. Lambai 1 ho to sirf multiplication kaafi hai.
7. **BM25 kya hai?** Keyword search jo kam milne wale alfaaz ko zyada ahmiyat deti hai.
8. **RRF kya hai?** Do rankings ko jorna: har list se 1 / (60 + rank) points milte hain.
9. **Reranking kya hai?** Sasti search 20 chunks deti hai, phir AI parh kar best 5 chunta hai.
10. **Hallucination se kaise bachte hain?** Prompt, source ka check, aur numbers ka check. Khatra kam hota hai, khatam nahi.
11. **Prompt injection kya hai?** Document mein chhupi hidayat. Hum text ko data kehte hain, tags mein rakhte hain, aur ek hamle wali PDF se test karte hain.
12. **Accuracy kaise naapi?** 40 sawal. Page milna aur jawab sahi hona alag alag gina, taake pata chale ghalti search ki hai ya jawab ki.
13. **Follow-up kaise chalta hai?** "and in 2023?" pehle poora sawal banta hai, kyun ke search ko pichli baat yaad nahi.
14. **Sab se mushkil bug?** Table mein saal sirf pehli row mein chhapa tha, is liye AI ne ghalat saal ka number diya. Hal: reader ab saal har row mein likhta hai.
15. **Aage kya behtar karenge?** Zyada aur asli users ke sawal, scans ke liye OCR, aur saal ka check.
