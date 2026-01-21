# Lisco Systems Advanced Chatbot

An intelligent chatbot for Lisco Systems' industrial printing products, powered by Meilisearch and OpenRouter AI.

## 🚀 Quick Start

### 1. First Time Setup (Sync Data)
```bash
python3 meilisearch_bot.py --sync
```
This will load all 123 products into Meilisearch.

### 2. Start the Chatbot
```bash
python3 meilisearch_bot.py
```

### 3. Ask Questions
Once the chatbot is running, you'll see:
```
==================================================
🤖 Lisco Systems Chatbot (OpenRouter)
Type 'exit' or 'quit' to stop.
==================================================

You: 
```

Now you can type your questions directly, for example:
- `compare H0906EI vs H1612GI`
- `what are your fastest solvent printers?`
- `suggest me some best inkjet ink`
- `tell me about UV printers with Epson heads`

### 4. Exit the Chatbot
Type `exit` or `quit` when done.

## 🎯 Advanced Features

### Supported Query Types:
- **Comparisons**: "compare H0906EI vs H1612GI"
- **Technical Specs**: "tell me about AQ1602UV specifications"
- **Recommendations**: "what are your best UV printers?"
- **Performance**: "show me your fastest printers"
- **Filtering**: "UV printers with Ricoh heads"
- **General**: "what do you offer for textile printing?"

### Intelligence Features:
- ✅ Multi-model comparison (side-by-side tables)
- ✅ Chat history (remembers context)
- ✅ Speed & width sorting
- ✅ Print head & ink type filtering
- ✅ Popular product prioritization
- ✅ Professional markdown formatting

## 🛠️ Configuration

Edit `config.json` to customize:
- Meilisearch URL and API key
- OpenRouter model (default: `openai/gpt-oss-120b`)
- Temperature and max tokens
- API endpoints

## 📊 Data

The chatbot indexes:
- 123 products from `lisco_products.json`
- Model IDs, print heads, ink types
- Technical specifications
- Speed and width metrics

## ⚠️ Troubleshooting

**Error: "Index not found"**
→ Run `python3 meilisearch_bot.py --sync` first

**Error: "Meilisearch unreachable"**
→ Make sure Meilisearch server is running on port 7701

**Error: "zsh: command not found"**
→ You're typing queries in the terminal. Run `python3 meilisearch_bot.py` first, THEN type your questions.

## 📝 Example Session

```
$ python3 meilisearch_bot.py

You: compare H0906EI vs H1612GI
Bot: [Generates detailed comparison table...]

You: which one is faster?
Bot: [Uses chat history to provide context-aware answer...]

You: exit
```

---

**Built with**: Meilisearch, OpenRouter AI, Python
