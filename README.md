<p align="center"><strong>English</strong> · <a href="README.ru.md">Русский</a></p>

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/documind.svg#still">
  <img src="docs/documind.svg" width="100%" alt="DocuMind AI finds 28 September 2027 in a document and shows the same date in the answer">
</picture>

[Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

# Find an answer in your documents

**DocuMind AI** lets you ask a question about the files you and your team keep together. It shows the relevant words from the document and links to the exact version they came from.

Imagine you need to renew a contract. You remember seeing two different deadlines. Which one should you put on your calendar?

## One question, two versions

> **What is the renewal notice deadline?**
>
> The renewal notice deadline is **28 September 2027**.
>
> [Service Agreement · Version 2 · Renewal](demo_data/Service%20Agreement%20v2.txt)

You can check this example right here. [The first agreement](demo_data/Service%20Agreement%20v1.txt) says **14 September**. The revised agreement moved the deadline by two weeks. The **Version 2** label tells you which file supports the answer.

[![DocuMind showing the renewal question, answer and supporting passage. Click to enlarge.](docs/screenshots/demo-answer.png)](docs/screenshots/demo-answer.png)

## What else can you ask?

| Ask about… | Try this question in the demo | Check the answer |
| --- | --- | --- |
| Time off | How many days of annual leave do full-time employees receive? | [24 days per calendar year](demo_data/Employee%20Handbook.txt) |
| Returns | How long do customers have to return an unused item? | [30 days from delivery](demo_data/Returns%20Policy.txt) |
| Contracts | Who should I send the notice to? | [The contract administrator](demo_data/Service%20Agreement%20v2.txt) |

Search all your files or pick just the ones you need. You can save a group of files for next time. Workspace owners can restrict uploads and use **Manage access** in the document dialog. Team members see answers only when they have access to the recorded sources. Your saved groups are personal.

## Try it on your computer

The demo comes with the three sample documents above. **No paid AI account or API key is needed.** In demo mode, DocuMind finds and quotes passages on your computer. If it cannot find enough evidence, it tells you.

> **Use fictional information only.** Anyone using the shared demo login can read the question history and open or delete uploaded files.

### 1. Start the demo

1. Install and open Docker Desktop, which runs the parts of the app together. On Linux, Docker Engine with Compose v2 also works.
2. On the project's GitHub page, choose **Code → Download ZIP**. Unzip the file and find the folder containing `docker-compose.yml`. Right-click that folder and choose **New Terminal at Folder** on macOS or **Open in Terminal** on Windows 11.
3. Copy these commands into the terminal, one at a time. The first run needs an internet connection to download the software.

```sh
docker compose up -d --build --wait
docker compose exec -T backend python backend/manage.py seed_demo
```

If you have Make, `make demo` runs both steps.

### 2. Check an answer

1. Open [DocuMind on this computer](http://localhost:8080) and choose **Explore demo workspace**.
2. Open **Documents** and wait for **Ready** next to the agreement.
3. In **Ask AI**, enter `What is the renewal notice deadline?` and select **Ask question**.
4. Look for **Version 2** under the answer. Open the source and check the date in **Renewal**. The sample keeps its original name, **Service Agreement v1**, even after a revision.

### 3. Try another file

In **Documents**, upload a **PDF**, **Word document (.docx)** or **plain text file (.txt)**. For a scanned PDF, check that you can select the text first. Image-only pages need text recognition before upload.

When a file changes, open it and choose **Upload new version**. The previous version stays searchable until the new one is ready. For a separate space, register an account and create an organization.

To stop the app, run `docker compose stop`. Files and accounts stay on your computer. Run `docker compose start` to return.

## For developers and administrators

The default setting is `AI_MODE=demo`. Switching to `AI_MODE=real` sends document text and questions to the configured AI provider and may incur charges. Review [security and retention](SECURITY.md) before using real data.

[Setup, reindexing and test results](docs/DEVELOPMENT.md) · [Architecture](docs/ARCHITECTURE.md) · [HTTP API](docs/API.md) · [Answer evaluation](docs/AI_EVALUATION.md) · [Apache 2.0 license](LICENSE)
