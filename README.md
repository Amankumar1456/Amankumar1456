# Aman Kumar

**Forward Deployed Engineer · LLM agents for regulated enterprise · Model talks, code decides**

I put LLM agents into systems where a wrong answer costs money: insurance cores, payments, scarce capacity.

For 4.5 years at Sapiens (Bengaluru) I've built and run **Life & Pension insurance platforms** in Java and Spring Boot. I **led production go-lives for 2 global insurers** (2024 WOW Award), integrated 15+ APIs across Billing, Collections and Payments, and triaged production incidents against client SLAs. I'm completing IIT Roorkee's PG program in Forward Deployed AI Engineering.

## How I build: deterministic boundaries

- **The model handles language; code owns decisions.** In [SetuHaul](https://github.com/Amankumar1456/SetuHaul), the LLM talks to drivers, but every dock-slot allocation comes from deterministic code behind atomic Redis holds.
- **Every claim is checked in code.** In [biomedical-hybrid-rag](https://github.com/Amankumar1456/biomedical-hybrid-rag), citations are validated against the retrieved set, and the system answers `INSUFFICIENT_EVIDENCE` rather than guessing.
- **Humans confirm irreversible actions.** In [Spotigo](https://github.com/Amankumar1456/Spotigoo), agents can operate 10 tools, but nothing is submitted without explicit human confirmation.

## Featured work

| Project | What it is | Status |
|---|---|---|
| [**SetuHaul**](https://github.com/Amankumar1456/SetuHaul) | LangGraph agent (Llama 3.3 70B via OpenRouter) that rebooks delayed trucks into warehouse dock slots. The LLM converses; deterministic code allocates. Atomic Redis `SET NX EX` holds stop double-booking. | Concurrency tests written; end-to-end eval not yet measured |
| [**biomedical-hybrid-rag**](https://github.com/Amankumar1456/biomedical-hybrid-rag) | Hybrid retrieval (BM25 + FAISS + reciprocal rank fusion) over 40K biomedical passages, with citations validated in code and an offline eval harness (Recall@K, MRR, nDCG). | Eval re-run in progress after fixing an index-coverage bug |
| [**Spotigo**](https://github.com/Amankumar1456/Spotigoo) | WebMCP hackathon build: civic-issue reporting that AI agents can operate through 10 in-browser tools, with explicit human confirmation before anything is submitted. | Hackathon submission |

## Stack

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/skills-dark.svg">
  <img src="assets/skills-light.svg" alt="Java, Spring, Python, FastAPI, PostgreSQL, Redis, MongoDB, Kafka, Docker, AWS, Git, Node.js" height="48">
</picture>

**AI:** LangGraph · LangSmith · MCP · RAG · FAISS · BM25 · tool calling · evals (Recall@K, MRR, nDCG, RAGAS)

## Contact

[![LinkedIn](https://img.shields.io/badge/LinkedIn-amankumar1456-0A66C2?style=flat)](https://www.linkedin.com/in/amankumar1456)
[![Email](https://img.shields.io/badge/Email-amankumar1456%40gmail.com-D14836?style=flat)](mailto:amankumar1456@gmail.com)
