# The RAG Architect's Handbook — Free Interactive Reader

**27 lessons, 8 parts.** Retrieval-Augmented Generation from first principles
to production architecture, advanced patterns (Self-RAG, CRAG, Agentic RAG,
GraphRAG, RAPTOR), evaluation, and interview mastery — closing with worked
design rounds and a real production case study (an enterprise multilingual
support chatbot on AWS).

After a lot of demand and DMs asking for this book, I've made it free to
read online, in full — no paywall.

**Read it here: [mrjaggu.github.io/RAG-learning](https://mrjaggu.github.io/RAG-learning/)**

The site is deployed via GitHub Pages straight from this repo — every push
to `main` rebuilds and redeploys it automatically via GitHub Actions.

## How this book is organized

Each lesson follows the same structure: the concept explained from mechanism
up, architecture diagrams where they clarify, concrete examples, comparison
tables for every major tradeoff, then an **Interview Corner** — the
questions asked on that topic, what each tests, the failure that sinks
candidates, and a spoken one-liner you can deliver under pressure.

- **Part I — Foundations** (Lessons 1–2)
- **Part II — The Indexing Pipeline** (Lessons 3–6)
- **Part III — The Retrieval Pipeline** (Lessons 7–9)
- **Part IV — Generation** (Lessons 10–11)
- **Part V — Advanced RAG Patterns** (Lessons 12–16)
- **Part VI — Evaluation** (Lesson 17)
- **Part VII — Production** (Lessons 18–22)
- **Part VIII — Interview Mastery** (Lessons 23–27)

## Repo layout

```
├── .github/workflows/deploy.yml   (GitHub Pages CI/CD)
├── chapters/                      (28 markdown files: overview + 27 lessons)
├── reader/                        (build tooling)
│   ├── build_reader_v2.py         builds index.html from chapters/
│   ├── reader-base.css
│   ├── reader-shell.js
│   └── manifest.json              (lesson → part mapping, from the split)
├── .nojekyll
└── index.html                     (built reader, deployed as-is)
```

## Rebuilding the reader

Whenever a chapter file under `chapters/` changes:

```bash
pip install markdown beautifulsoup4
python3 reader/build_reader_v2.py
```

This regenerates `index.html` (and a duplicate
`RAG-Architects-Handbook-Reader.html`) at the repo root, which GitHub Pages
serves directly. Commit and push — the Actions workflow deploys automatically.

## Connect

[LinkedIn](https://www.linkedin.com/in/ajayjangid21/) | [Medium](https://medium.com/@jangidajay271) | [Email](mailto:jangidajay271@gmail.com)
