from ingest import ingest_all_pdfs
from chatbot import ask_question

# 🔥 Ingest ALL PDFs inside /data
ingest_all_pdfs()

while True:
    query = input("\nAsk a question (or 'exit'): ")
    if query.lower() == "exit":
        break

    answer = ask_question(query)
    print("\n🤖 Answer:\n", answer)