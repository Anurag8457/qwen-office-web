# Qwen Assistant (Local Web UI for Ollama)

A clean, friendly, zero-dependency web interface for running Qwen (and any other Ollama model) privately on your own computer.

- **100% Local & Private:** Connects directly to the Ollama app on your own machine (`http://127.0.0.1:11434`).
- **Natural & Friendly Tone:** Includes conversation styles (**Natural & Friendly**, **Workplace & Emails**, **Coding Helper**, or **Custom**) so replies read clearly and naturally.
- **Quick Reply vs. Thoughtful Mode (`Ctrl+Shift+T`):** One toggle switch to flip between instant replies (thinking off) and deeper step-by-step reasoning (thinking on).
- **Zero Dependencies:** Pure HTML/CSS/JS + Python 3 standard library. Works completely offline after cloning.

---

## Step-by-Step Setup

### 1. Install Ollama & Download a Model
If you don't have Ollama yet, install it from [ollama.com](https://ollama.com) and pull a Qwen model in your terminal:

```bash
ollama pull qwen3.5:4b-mtp-q4_K_M
# or for higher accuracy:
ollama pull qwen3.5:9b
```

Make sure Ollama is running on your computer.

### 2. Get This Project
**Option A — Clone with Git:**
```bash
git clone https://github.com/Anurag8457/qwen-office-web.git
cd qwen-office-web
```

**Option B — Download ZIP (No Git Needed):**
1. Click the green **Code** button on GitHub → **Download ZIP**.
2. Extract the ZIP folder anywhere on your computer.

### 3. Launch the Web Interface
- **Windows:** Double-click **`start-windows.bat`** (or run `python server.py --open`).
- **macOS / Linux:**
  ```bash
  chmod +x start.sh
  ./start.sh
  ```

Your default browser will open automatically (at `http://127.0.0.1:8080`, or the next free port if `8080` is in use). Select your downloaded model at the top and start chatting.

---

## Everyday Tips
- **Switch Speed vs. Reasoning (`Ctrl+Shift+T`):** Keep **Quick Reply (Fast)** on for daily emails, summaries, and quick edits; toggle **Thoughtful Mode (Deeper)** on for tricky debugging or multi-step logic.
- **Conversation Styles:** Use **Natural & Friendly** for everyday conversation, **Workplace & Emails** for polished drafts, **Coding Helper** for code review, or **Custom** (configured in **Preferences**).
- **Save Notes:** Click **Save Notes** anytime to export the chat as a Markdown (`.md`) file.
- **Add Image:** Attach screenshots or images when using multimodal models like Qwen 3.5.

## Optional Configuration (`config.json`)
You can customize the default title, port, or default model in `config.json`:

```json
{
  "title": "Qwen Assistant",
  "host": "127.0.0.1",
  "port": 8080,
  "ollama_url": "http://127.0.0.1:11434",
  "default_model": ""
}
```
