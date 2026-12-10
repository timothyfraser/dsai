# 🚧 COURSE STILL IN DEVELOPMENT (2027) 🚧

> **This is the spring 2027 version of the course, and it is still being built.** Files may change before the term starts.
> Looking for the finished spring 2026 version? Use the [`v2026` branch](https://github.com/timothyfraser/dsai/tree/v2026).

---

![Banner Image](docs/images/banner.png)

# `dsai` - Data Science and AI for Systems Engineering

*Course repository for SYSEN 5381: Data Science and AI for Systems Engineering*

> This repository contains code and exercises for the course **Data Science and AI for Systems Engineering**, henceforth **DSAI**. Students will build skills for modern **AI** applications using **APIs** and **Apps**.

> You may use **Python**, **R**, or another language/framework of your choosing. Lessons and starter code are provided in R and/or Python. You may even mix and match at times, writing an **API** in Python and an **App** in R, etc.

---

## 📚 QUICK LINKS

- [SCHEDULE](docs/READ_schedule.md)
- [CANVAS](https://canvas.cornell.edu/courses/81764)
- [SYLLABUS](#YOUR-SYLLABUS)
- [Questions?](#-questions)

---

### 🎯 ABOUT THIS COURSE

Modern engineering systems increasingly rely on cloud-based, AI-driven data processing, automation, and analytics. This course equips Systems Engineering students with the coding skills needed to interact with cloud-hosted data, automate workflows, and build scalable AI-powered apps and analytics. Students will gain hands-on experience in querying web APIs, building APIs, and leveraging AI models for automation. Topics include API calls, querying Generative AI, and automation, all to serve automated data reporting. Participants will learn to examine and critique uses of AI in modern systems, considering risk, value, tradeoffs, and policy issues for the customer and society. By the end of the course, students will have built cloud-hosted, AI-powered applications and reporting systems that can dynamically retrieve, process, and visualize data using generative AI. Students are expected to spend 3-4 hours per week per credit hour. Intended for graduate students performing technical tasks interested in software development or data analytics.

## 📋 YOUR SYLLABUS

See course details in the [`docs/`](docs/) folder! Includes:

- [📌 READ: Course Details](docs/READ_course_details.md)
- [📌 READ: Course Assignments](docs/READ_assignments.md)
    - [Assignment Breakdown](docs/READ_assignments.md#-assignment-breakdown)
    - [Grading Practices and Policies](docs/READ_assignments.md#-grading-practices-and-policies)
    - [Grading Scale](docs/READ_assignments.md#-grading-scale)
- [📌 READ: Course Materials](docs/READ_course_materials.md)
    - [Readings](docs/READ_course_materials.md#-readings)
    - [Software](docs/READ_course_materials.md#-software)
- [📌 READ: Course Schedule](docs/READ_schedule.md)


<!-- book:start -->
## 📘 Course book

The course book is live at [https://teach.systems-apps.com/dsai/](https://teach.systems-apps.com/dsai/): 23 modules, each with its page and the chapter folder that goes with it.

- Module 1: Set up, and query your first API · [page](https://teach.systems-apps.com/dsai/modules/module-01/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/01_query_api)
- Module 2: Productivity with AI · [page](https://teach.systems-apps.com/dsai/modules/module-02/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/02_productivity)
- Module 3: AI as an API, and evals · [page](https://teach.systems-apps.com/dsai/modules/module-03/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/03_query_ai)
- Module 4: Deployment · [page](https://teach.systems-apps.com/dsai/modules/module-04/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/07_deployment)
- Module 5: Function calling, agents with tools, and your first MCP server · [page](https://teach.systems-apps.com/dsai/modules/module-05/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/06_function_calling)
- Module 6: Data management · [page](https://teach.systems-apps.com/dsai/modules/module-06/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/16_data_management)
- Module 7: RAG: retrieval-augmented generation, and alternatives · [page](https://teach.systems-apps.com/dsai/modules/module-07/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/12_rag)
- Module 8: Agents: prompts, roles, rules, many agents · [page](https://teach.systems-apps.com/dsai/modules/module-08/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/05_agents)
- Module 9: Pipelines and cron · [page](https://teach.systems-apps.com/dsai/modules/module-09/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/13_pipelines)
- Module 10: AI in the browser · [page](https://teach.systems-apps.com/dsai/modules/module-10/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/91_browser_ai)
- Module 11: Evaluation · [page](https://teach.systems-apps.com/dsai/modules/module-11/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/04_evaluation)
- Module 12: Better user interfaces · [page](https://teach.systems-apps.com/dsai/modules/module-12/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/92_interfaces)
- Module 13: Decision support · [page](https://teach.systems-apps.com/dsai/modules/module-13/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/18_decision_support)
- Module 14: Hackathon · [page](https://teach.systems-apps.com/dsai/modules/module-14/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/10_hackathon)
- Module 15: A bounded autonomous agent over HTTP · [page](https://teach.systems-apps.com/dsai/modules/module-15/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/93_autonomous_agents)
- Module 16: Local agents: a small model, a strict contract, a real job · [page](https://teach.systems-apps.com/dsai/modules/module-16/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/11_local_agents)
- Module 17: Vision models · [page](https://teach.systems-apps.com/dsai/modules/module-17/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/14_vision)
- Module 18: Audio models: listen, transcribe, speak · [page](https://teach.systems-apps.com/dsai/modules/module-18/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/15_audio)
- Module 19: Geo LLMs: addresses, parcels, places · [page](https://teach.systems-apps.com/dsai/modules/module-19/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/17_geo_llms)
- Module 20: Models on your phone · [page](https://teach.systems-apps.com/dsai/modules/module-20/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/94_phone_models)
- Module 21: APIs that sleep: scale to zero · [page](https://teach.systems-apps.com/dsai/modules/module-21/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/09_scale_to_zero)
- Module 22: Data architecture: where each piece of data lives · [page](https://teach.systems-apps.com/dsai/modules/module-22/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/08_data_architecture)
- Module 23: Finale · [page](https://teach.systems-apps.com/dsai/modules/module-23/) · [folder](https://github.com/timothyfraser/dsai/tree/v2027/19_finale)
<!-- book:end -->

## 🧱 Course folders (2027)

- [00_quickstart](00_quickstart/)
- [01_query_api](01_query_api/)
- [02_productivity](02_productivity/)
- [03_query_ai](03_query_ai/)
- [04_evaluation](04_evaluation/)
- [05_agents](05_agents/)
- [06_function_calling](06_function_calling/)
- [07_deployment](07_deployment/)
- [08_data_architecture](08_data_architecture/)
- [09_scale_to_zero](09_scale_to_zero/)
- [10_hackathon](10_hackathon/)
- [11_local_agents](11_local_agents/)
- [12_rag](12_rag/)
- [13_pipelines](13_pipelines/)
- [14_vision](14_vision/)
- [15_audio](15_audio/)
- [16_data_management](16_data_management/)
- [17_geo_llms](17_geo_llms/)
- [18_decision_support](18_decision_support/)
- [19_finale](19_finale/)
- [91_browser_ai](91_browser_ai/)
- [92_interfaces](92_interfaces/)
- [93_autonomous_agents](93_autonomous_agents/)
- [94_phone_models](94_phone_models/)
- [docs](docs/)

### Check scripts

Each chapter folder holds the small scripts, check scripts and example files written for that chapter of the course book. The chapter page in the book prints them in full and tells you where to save them. If you cloned this repository, they are already here.

- **A check script** (`check.sh`, `check.py` or `check.mjs`). It runs the chapter's lab or practice checks and prints one line for each, starting with `PASS` or `FAIL`.
- **A stub mode.** Most check scripts read an environment variable such as `API_STUB=1`, `LLM_STUB=1` or `EDGE_STUB=1`. With it set, the script checks a small example built in, instead of your own work, so you can see every check pass before you start. Where a script also accepts `=bad`, it checks an example broken on purpose, so you can see a failure.
- **Example files** the chapter's steps use: sample data, a toy project, or a fixture folder.

Every file starts with a comment that names its chapter. Read that comment and the chapter page before you run anything. A chapter whose folder holds only a decision check has no run-it-yourself lab script; the check reads your `DECISION.md`.

The starter projects for a React page over an API are in [`.claude/scaffolds/react-api/`](.claude/scaffolds/react-api/). The starter for your first MCP server is in [`06_function_calling/mcp-server/`](06_function_calling/mcp-server/).

---





# 💬 Questions?

Reach out via Canvas or use EdDiscussion. You're not expected to know everything upfront — the point is to **try**, **fail**, **fix**, and **learn**!

---

![](docs/images/icons.png)

---

← 🏠 [Back to Top](#Table-of-Contents)