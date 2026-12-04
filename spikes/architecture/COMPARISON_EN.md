---
title: "Backend architecture comparison: AREA project"
description: "Definitions, presentation and comparison of the monolith, the modular monolith with workers and microservices for the AREA application server."
version: "1.2.0"
date: "2026-12-04"
authors: ["Leroy Antoine"]
lang: "en"
tags: ["architecture", "monolith", "modular-monolith", "workers", "microservices", "AREA"]
---

# Backend architecture comparison: AREA project

> [Lire ce document en français](COMPARISON_FR.md)

| | |
|---|---|
| **Purpose** | Compare three possible architectures for the AREA application server, and explain the concepts needed to understand them |
| **Chosen stack** | FastAPI (backend) · React (web) · React Native (mobile) · PostgreSQL (database) |
| **Architectures compared** | Monolith · Modular monolith with workers · Microservices |
| **Recommendation** | [Modular monolith with workers](#recommendation) |

---

<a id="table-of-contents"></a>

## Table of contents

- [A. Definitions and explanations](#part-a)
    - [A.1 Building blocks](#a1)
    - [A.2 Architectures](#a2)
    - [A.3 Background work](#a3)
    - [A.4 AREA vocabulary](#a4)
    - [A.5 Reliability and operations](#a5)
- [B. Architectures](#part-b)
    - [1. Monolith](#b1)
    - [2. Modular monolith with workers](#b2)
    - [3. Microservices](#b3)
- [C. Comparison table](#part-c)
- [D. Conclusion](#part-d)

---

<a id="part-a"></a>

## A. Definitions and explanations

Each concept is explained in simple terms, often with an analogy. In the rest of the document, each defined term links back to its definition here.

**Alphabetical index:** [Action](#action) · [API](#api) · [API Gateway](#api-gateway) · [Broker](#broker) · [Client](#client) · [Connector](#connector) · [Container](#container) · [Coupling](#coupling) · [Data consistency](#data-consistency) · [Database](#database) · [Dead letter](#dead-letter) · [Deployment](#deployment) · [Docker Compose](#docker-compose) · [Hook](#hook) · [HTTP request](#http-request) · [Idempotency](#idempotency) · [Job (task)](#job) · [Job queue](#job-queue) · [Latency](#latency) · [Logs](#logs) · [Microservice](#microservice) · [Modular monolith](#modular-monolith) · [Module](#module) · [Monolith](#monolith) · [Observability](#observability) · [Polling](#polling) · [Process](#process) · [REAction](#reaction) · [Replica](#replica) · [Retry](#retry) · [Scalability](#scalability) · [Scheduler](#scheduler) · [Server (backend)](#server) · [Single point of failure (SPOF)](#spof) · [Software architecture](#software-architecture) · [Synchronous and asynchronous](#sync-async) · [Timeout](#timeout) · [Tracing](#tracing) · [Transaction](#transaction) · [Webhook](#webhook) · [Worker](#worker) · [Workflow (AREA)](#workflow)

<a id="a1"></a>

### A.1 Building blocks

<a id="client"></a>

#### Client

The application the user interacts with: here, the React website and the React Native mobile app. A client holds no business logic: it displays data and sends the user's actions to the [server](#server).

> **Analogy:** the client is the remote control. It has no intelligence of its own; it sends orders to the TV.

<a id="server"></a>

#### Server (backend)

The program that holds the business logic and the data. It receives requests from the [clients](#client), processes them and sends back a response. In AREA, it is the FastAPI application.

<a id="api"></a>

#### API

The "menu" the [server](#server) offers to the [clients](#client): the list of available operations (log in, create an AREA, list services…) and the exact shape of the data to send and receive. In AREA, the API is described by an OpenAPI specification, which acts as the contract between the backend and the clients.

> **Analogy:** in a restaurant, the menu tells you what you can order and how. You don't walk into the kitchen; you go through the menu.

<a id="http-request"></a>

#### HTTP request

A message sent by a [client](#client) to the [server](#server) to use the [API](#api), for example `POST /login`. The server answers with a status code (200 when everything is fine, 401 when unauthorized, 500 on error…) and data.

<a id="process"></a>

#### Process

A running program. The same code can be started several times, as several independent processes: if one crashes, the others keep running.

> **Analogy:** a recipe is the code; each cook preparing it at the same time is a process.

<a id="container"></a>

#### Container

An isolated "box" (created with Docker) holding a [process](#process) and everything it needs to run: the language, the libraries, the configuration. A container behaves the same way on any machine.

<a id="docker-compose"></a>

#### Docker Compose

A tool that describes, in a single file (`docker-compose.yml`), all the [containers](#container) of a project and how they communicate, then starts them all with a single command. The AREA subject requires it to build and run the product.

<a id="database"></a>

#### Database

The program that stores data durably: users, AREAs, tokens, history. In AREA, it is PostgreSQL.

<a id="transaction"></a>

#### Transaction

A group of operations on the [database](#database) that **all** succeed or **all** fail. There is never an in-between state.

> **Analogy:** a bank transfer. You never debit one account without crediting the other: either both happen, or neither does.

<a id="a2"></a>

### A.2 Architectures

<a id="software-architecture"></a>

#### Software architecture

The way a piece of software is split into parts, and how those parts communicate. It determines what will be easy or hard to do later: adding a feature, supporting more users, surviving a failure.

<a id="monolith"></a>

#### Monolith

An application whose whole backend is **a single program**: one codebase and one [deployment](#deployment). All its parts run together, in the same [process](#process) (or in several identical copies of that process), and call each other directly, like plain functions.

> **Analogy:** a restaurant where a single person takes the orders, cooks and does the dishes.

<a id="module"></a>

#### Module

A part of the code that groups everything related to one topic (authentication, workflows, connectors…) and only exposes a clear interface to the other parts. The rest of its inner workings stays hidden.

> **Analogy:** a labelled drawer. You know what it holds without having to rummage through it.

<a id="modular-monolith"></a>

#### Modular monolith

A [monolith](#monolith) whose code is organized into well-separated [modules](#module), with clear rules about who may call whom. It is still a single codebase and a single deployment, but organized as if it could be split one day.

<a id="microservice"></a>

#### Microservice

A small, independent application that handles **a single domain** (authentication, for example). It has its own code, its own [container](#container) and often its own [database](#database). A microservices architecture combines several of these applications, which communicate **over the network**.

> **Analogy:** a shopping mall. Each shop is independent, with its own staff and stock, and they talk to each other by phone.

<a id="coupling"></a>

#### Coupling

How much two parts of the software depend on each other. **Tight** coupling means changing one forces you to change the other; **loose** coupling lets them evolve separately. A good [architecture](#software-architecture) aims for loose coupling.

<a id="api-gateway"></a>

#### API Gateway

In a [microservices](#microservice) architecture, the single entry point that receives every [request](#http-request) from the [clients](#client) and forwards it to the right service.

> **Analogy:** the mall's front desk, which tells you which shop to go to.

<a id="a3"></a>

### A.3 Background work

<a id="sync-async"></a>

#### Synchronous and asynchronous

- **Synchronous:** the task is done **while** the requester waits, and the answer comes when it is finished.
- **Asynchronous:** the task is recorded, the requester gets an immediate answer ("noted"), and the work happens later, in the background.

> **Analogy:** a phone call is synchronous (you wait on the line for the answer); a letter is asynchronous (you send it and move on).

<a id="job"></a>

#### Job (task)

A unit of work to run in the background, described by data: for example "check new emails for user 12" or "run workflow 7 with this data".

<a id="job-queue"></a>

#### Job queue

A waiting list where [jobs](#job) are dropped off and where [workers](#worker) pick them up in order. Jobs stay in it until they are finished: a crash does not make them disappear. It can be a simple table in PostgreSQL, or a dedicated tool (a [broker](#broker)).

> **Analogy:** the order tickets hanging between the dining room and the kitchen of a restaurant.

<a id="broker"></a>

#### Broker

Software specialized in managing [job queues](#job-queue) or messages, such as Redis or RabbitMQ. It provides ready-made features (priorities, delays, [retries](#retry), monitoring), but it is one more [container](#container) and one more technology to master.

<a id="worker"></a>

#### Worker

A [process](#process) separate from the [API](#api), which does not answer users. It takes [jobs](#job) from the [queue](#job-queue) and runs them in the background. Several can be started to handle more work in parallel.

> **Analogy:** the API is the waiter, who takes orders and comes straight back to the customers; the worker is the kitchen, which cooks the dishes at its own pace.

<a id="scheduler"></a>

#### Scheduler

A [process](#process) that triggers actions at specific times or at regular intervals. In AREA, it regularly drops [hook](#hook) checks into the [queue](#job-queue). It must be **unique**, otherwise each job would be scheduled several times.

> **Analogy:** an alarm clock, or a calendar reminding you "time to check the mail".

<a id="a4"></a>

### A.4 AREA vocabulary

<a id="action"></a>

#### Action

An event occurring in an external service that the product must detect: an email received, a file added, an issue created.

<a id="reaction"></a>

#### REAction

A task the product performs in an external service in response to an [Action](#action): sending a message, creating a file, updating a row.

<a id="workflow"></a>

#### Workflow (AREA)

A chain of nodes created by the user: a triggering [Action](#action), then one or more [REActions](#reaction), with an optional condition. An AREA is the simplest workflow: one Action linked to one REAction. A workflow is **data** stored in the [database](#database), not a program.

<a id="hook"></a>

#### Hook

The mechanism that **detects** that an [Action](#action) has happened and triggers the matching [workflow](#workflow), even when no [client](#client) is open. A hook works through [polling](#polling) or a [webhook](#webhook). It must avoid processing the same event more than once.

> **Analogy:** a lookout who keeps watch and raises the alarm when something happens.

<a id="polling"></a>

#### Polling

One way to run a [hook](#hook): asking the external service **at regular intervals** whether something new happened ("any new emails since 2:02 pm?").

> **Analogy:** checking your mailbox every hour.

<a id="webhook"></a>

#### Webhook

The other way to run a [hook](#hook): the external service **notifies** the server by sending it a [request](#http-request) as soon as an event occurs. It is more responsive than [polling](#polling), but the server must be reachable from the internet, which a local server is not.

> **Analogy:** the mail carrier ringing your doorbell when a parcel arrives.

<a id="connector"></a>

#### Connector

The code that lets the product work with an external service (Gmail, Discord, GitHub…). It describes the available [Actions](#action) and [REActions](#reaction) and their parameters, and contains the actual calls to the service's API.

<a id="a5"></a>

### A.5 Reliability and operations

<a id="latency"></a>

#### Latency

The time between sending a [request](#http-request) and receiving the response. A function call inside the same program takes a few nanoseconds; a network call between two [containers](#container), a few milliseconds; a call to an external API such as Gmail, often several hundred milliseconds.

<a id="timeout"></a>

#### Timeout

The maximum time you accept to wait for a response. Beyond it, you give up and treat the call as failed, instead of waiting forever.

<a id="spof"></a>

#### Single point of failure (SPOF)

A part of the system whose failure stops the **whole** system. A good [architecture](#software-architecture) reduces their number.

> **Analogy:** the only road leading to a village. If it is cut off, nobody gets through.

<a id="retry"></a>

#### Retry

Automatically trying again an operation that failed because of a temporary error, a limited number of times, usually with growing delays between attempts.

<a id="idempotency"></a>

#### Idempotency

The property of an operation that produces **the same result** whether it runs once or several times. It makes [retries](#retry) safe: you don't post the same message three times because you retried three times.

> **Analogy:** pressing an elevator call button several times. The elevator only comes once.

<a id="dead-letter"></a>

#### Dead letter

A store holding the [jobs](#job) that still failed after all their [retries](#retry), so they can be inspected and replayed later instead of being lost.

> **Analogy:** the post office's undeliverable mail department.

<a id="data-consistency"></a>

#### Data consistency

Keeping the data correct and compatible with itself. With a single [database](#database), [transactions](#transaction) guarantee it easily. With several databases, you have to synchronize them yourself, which is hard.

<a id="scalability"></a>

#### Scalability

A system's ability to handle more work or more users by adding resources: a more powerful machine, or several [replicas](#replica) of the same [process](#process).

<a id="replica"></a>

#### Replica

An additional copy of a [process](#process) doing the same work as the original, to share the load or take over in case of failure.

<a id="logs"></a>

#### Logs

The journal of what a program does: requests received, errors, important events. It is the first thing to check when something goes wrong.

<a id="tracing"></a>

#### Tracing

Following the full path of a single request across several [processes](#process) or services, thanks to a shared identifier. Essential when a request goes through several [microservices](#microservice).

<a id="observability"></a>

#### Observability

The ability to understand what is happening inside the system from the outside, through [logs](#logs), metrics (number of runs, failure rate, durations) and [tracing](#tracing).

<a id="deployment"></a>

#### Deployment

Building and starting a version of the software in its environment. In AREA, it is done with [Docker Compose](#docker-compose).

[↑ Back to table of contents](#table-of-contents)

---

<a id="part-b"></a>

## B. Architectures

<a id="b1"></a>

### 1. Monolith

#### 1.A Definition

A [monolith](#monolith) puts the whole backend in **a single program**, running as **a single [process](#process)**: the [API](#api), the [hooks](#hook), [workflow](#workflow) execution and the [connectors](#connector) all live together.

#### 1.B Explanation

```mermaid
flowchart TB
    W["Web (React)"] & M["Mobile (React Native)"] -->|HTTP| APP
    subgraph APP["FastAPI application: a single process"]
        direction TB
        A1["Authentication · Services · AREA"]
        A2["Hooks (background loop)"]
        A3["Workflow execution · Connectors"]
    end
    APP --> DB[("PostgreSQL")]
```

In practice, for AREA:

1. The [clients](#client) send their [requests](#http-request) to the FastAPI application, which processes them.
2. In the **same** process, a background loop handles [polling](#polling) for the [hooks](#hook).
3. When a hook detects an [Action](#action), the same process runs the [workflow](#workflow): it calls the external services for each [REAction](#reaction).

It is the simplest architecture to get started with. Its weak point is that **everything shares the same process**: background work and user responses compete with each other, and a single failure stops everything.

> [!WARNING]
> FastAPI offers `BackgroundTasks`, which run after the response has been sent. They run in the same process as the API: they are lost if the API restarts, and never run if no request comes in. They therefore cannot run hooks.

#### 1.C Pros and cons

| Pros | Cons |
|---|---|
| Very simple to set up and understand | The single [process](#process) is a [single point of failure](#spof): a crash takes down the API **and** the hooks |
| Only one application [container](#container) to run | Work in progress is lost on a crash, unless it is persisted in the database, which amounts to building a [job queue](#job-queue) and moves towards option 2 |
| Instant internal calls, no network [latency](#latency) | A slow external service can slow down user responses if the code uses blocking calls, or if background work saturates the process. FastAPI's asynchronous mode reduces this risk without removing it |
| One [database](#database), [consistency](#data-consistency) guaranteed by [transactions](#transaction) | [Scaling](#scalability) is a problem: with two [replicas](#replica), every hook runs twice, unless a database lock makes a single replica handle them |
| Easy debugging: one program, [logs](#logs) in one place | Code tends to become messy without splitting rules, with tight [coupling](#coupling) |
| No new technology or concept beyond FastAPI and PostgreSQL | Everything is redeployed on every change, even a minor one |

[↑ Back to table of contents](#table-of-contents)

---

<a id="b2"></a>

### 2. Modular monolith with workers

> [!NOTE]
> **Name of this architecture:** there is no single name. **Modular monolith** describes how the code is organized, and the **API + workers** model (also called **web + worker**) describes how it is split into processes. This architecture combines both.

#### 2.A Definition

A **single codebase**, organized into [modules](#module) like a [modular monolith](#modular-monolith), but run as **several specialized [processes](#process)**: the [API](#api) answers the [clients](#client), a [scheduler](#scheduler) plans the background work, and [workers](#worker) execute it. These processes communicate through a [job queue](#job-queue).

#### 2.B Explanation

```mermaid
flowchart TB
    W["Web (React)"] & M["Mobile (React Native)"] -->|HTTP| API["<b>FastAPI API</b><br/>answers clients, validates<br/>and stores AREAs"]
    API --> DB[("<b>PostgreSQL</b><br/>data + job queue")]
    S["<b>Scheduler (single)</b><br/>drops hook checks<br/>into the queue"] <--> DB
    DB -->|workers pick up jobs| WK["<b>Worker(s) ×N</b><br/>run hooks and workflows"]
    WK -->|calls| EXT["Gmail, Discord…"]
```

**Role of each process:**

| Process | Role | Count |
|---|---|---|
| FastAPI API | Authentication, OAuth, service catalogue, creation and validation of [workflows](#workflow), reading the history. No long calls to external services during a user [request](#http-request) | 1 or more |
| [Scheduler](#scheduler) | Looks up in the [database](#database) which [hooks](#hook) need checking and drops the matching [jobs](#job) into the [queue](#job-queue) | **Exactly 1** |
| [Workers](#worker) | Take jobs, [poll](#polling) the hooks, run the workflows, record the history | 1 or more, set by configuration |

**Life of an AREA, step by step:**

1. The user creates an AREA from the web client. The API validates it and stores it in the database.
2. Every minute, the [scheduler](#scheduler) drops a "check this AREA's hook" job into the [queue](#job-queue).
3. A [worker](#worker) takes the job and queries the external service ([polling](#polling)).
4. If it detects an [Action](#action), it runs the [workflow](#workflow): condition, then [REActions](#reaction).
5. It records the result in the history, which the web and mobile clients read through the API.

**The job queue, two options:**

| Option | Principle | Pros | Cons |
|---|---|---|---|
| **PostgreSQL table** | [Jobs](#job) are rows in a table. The `SELECT ... FOR UPDATE SKIP LOCKED` query guarantees that two [workers](#worker) never take the same one | Nothing to install, [transactional](#transaction) with the product's data | Advanced features ([retries](#retry), delays, monitoring) must be written by hand |
| **Dedicated [broker](#broker)** (Redis with ARQ, Dramatiq, Celery or Taskiq) | Specialized software manages the queue | Ready-made advanced features, monitoring tools | One more [container](#container) and one more technology |

**One codebase, several entry points.** All processes share the [modules](#module); only the startup point changes:

```text
backend/
├── app/
│   ├── modules/
│   │   ├── auth/          ← accounts, OIDC, service OAuth
│   │   ├── services/      ← catalogue, subscriptions
│   │   ├── workflows/     ← model, validation, execution engine
│   │   ├── hooks/         ← Action detection
│   │   └── connectors/    ← one folder per external service
│   ├── api.py             ← API entry point
│   ├── scheduler.py       ← scheduler entry point
│   └── worker.py          ← worker entry point
└── Dockerfile             ← a single image for all three
```

In [Docker Compose](#docker-compose), the API, the scheduler and the workers are three services using **the same image** with different start commands. A [connector](#connector) is therefore written only once: the API uses its description (for the catalogue and validation), and the workers use its execution.

#### 2.C Pros and cons

| Pros | Cons |
|---|---|
| [Hooks](#hook) run continuously, independently of the API, even with no [client](#client) open | More moving parts than a plain [monolith](#monolith): three [processes](#process) and a [job queue](#job-queue) to design |
| A slow external service only keeps the [workers](#worker) busy: the API stays responsive | If every worker is waiting on a slow external service, other workflows fall behind: [timeouts](#timeout) and enough workers are needed |
| A crashing worker does not take down the API, and its [jobs](#job) stay in the queue | A job interrupted by a crash is picked up again, so it may run twice: REActions must be [idempotent](#idempotency) |
| Simple [scaling](#scalability): add workers through configuration | The [scheduler](#scheduler) must stay unique, and it is a [single point of failure](#spof) for background work: if it stops, no hook is scheduled anymore, even though the API keeps working |
| One [database](#database): [consistency](#data-consistency) stays simple | PostgreSQL becomes the central piece: it holds both the data and the queue. If it goes down, everything stops, and the queue adds load to it (workers poll it regularly) |
| One codebase organized into [modules](#module): controlled [coupling](#coupling), easy for the whole team to understand | Module boundaries are not enforced by the language: without checked rules, the code drifts towards tight coupling |
| Directly prepares the ENG-ASYNC, ENG-RETRY ([retries](#retry) and [dead letter](#dead-letter)) and SYS-OBS catalogue features | The API, the scheduler and the workers share the same image: changing one module means redeploying them together |
|  | Errors happening in the workers are not visible to the user without an execution history |
|  | [Asynchronous](#sync-async) work is somewhat harder to test and debug than synchronous code |

[↑ Back to table of contents](#table-of-contents)

---

<a id="b3"></a>

### 3. Microservices

#### 3.A Definition

The backend is split into several [microservices](#microservice), each responsible for one domain, with its own code, its own [container](#container) and often its own [database](#database). They communicate **over the network**, through [HTTP requests](#http-request) or through messages via a [broker](#broker). An [API Gateway](#api-gateway) acts as the entry point for the [clients](#client).

#### 3.B Explanation

```mermaid
flowchart TB
    W["Web (React)"] & M["Mobile (React Native)"] --> GW["API Gateway"]
    GW --> AUTH["Auth service"] & SVC["Services service"] & WF["Workflows service"]
    AUTH --> DB1[("DB 1")]
    SVC --> DB2[("DB 2")]
    WF --> DB3[("DB 3")]
    WF -->|messages| BR["Broker (Redis)"]
    BR --> HK["Hooks service"]
```

In practice, for AREA:

1. The [client](#client) sends its [request](#http-request) to the [API Gateway](#api-gateway), which forwards it to the right service.
2. To create an AREA, the Workflows service must **query over the network** the Auth service (is the user logged in?) and the Services service (is the user subscribed to Gmail?).
3. Each service owns its data. When a user deletes their account, **every** service involved must be notified, with no shared [transaction](#transaction) to guarantee that everything was done.
4. A single user action goes through several services: understanding an error requires [tracing](#tracing) across them.

Every call between services adds [latency](#latency) and a risk of failure: [timeouts](#timeout), [retries](#retry) and [idempotency](#idempotency) are needed **inside** the backend itself, not only towards external services.

#### 3.C Pros and cons

| Pros | Cons |
|---|---|
| A failure stays isolated to a single service | Every network call between services can fail: many new error cases to handle |
| Fine-grained [scaling](#scalability): only the overloaded service is duplicated | Higher [latency](#latency): a request goes through several services |
| Each service can evolve and be [deployed](#deployment) separately | [Data consistency](#data-consistency) is hard across several databases, with no shared [transaction](#transaction) |
| Suited to large organizations where each team owns a service | Hard debugging: requires [tracing](#tracing) across services and advanced [observability](#observability) |
| Each service can use a different technology | Many [containers](#container) to configure, secure and run |
| High learning value: sought-after skills (containers, messaging, tracing) | Steep learning curve for a team that has never done it |
| | Splitting too early freezes service boundaries that are costly to change |

[↑ Back to table of contents](#table-of-contents)

---

<a id="part-c"></a>

## C. Comparison table

Assessment in the AREA context: a student team, a few weeks of development, an MVP due at week four, and a handful of users during demonstrations.

**Legend:** ✅ favourable, no reservation · ⚠️ mixed or conditional · ❌ unfavourable. Each icon summarizes the text of its cell.

| Criterion | Monolith | Modular monolith + workers | Microservices |
|---|---|---|---|
| **Setup complexity** | ✅ Very low | ⚠️ Low to medium | ❌ High |
| **Learning curve for the team** | ✅ Low | ✅ Low: only the [worker](#worker) and the [queue](#job-queue) are new | ❌ High |
| **Time to reach the MVP** | ✅ Short | ⚠️ Short to medium | ❌ Long |
| **[Hooks](#hook) with no client open** | ⚠️ Possible but fragile (inside the API process) | ✅ Built in ([scheduler](#scheduler) + workers) | ✅ Built in (dedicated service) |
| **API isolation from a slow external service** | ⚠️ Partial: FastAPI's async mode helps, but a blocking call or a burst of background work slows the API down | ✅ Yes: only the workers wait | ✅ Yes |
| **Background work saturation** | ❌ Shared with the API | ⚠️ When all workers are busy, other workflows fall behind: add workers and [timeouts](#timeout) | ⚠️ Same risk inside the service concerned |
| **Fault tolerance** | ❌ Low: [single point of failure](#spof) | ⚠️ Good for the API, but the database and the scheduler remain single points of failure | ⚠️ Good in theory, but many new network failure cases |
| **Work lost on a crash** | ❌ Yes, unless work is persisted in the database | ✅ No: [jobs](#job) stay in the queue | ⚠️ No, if messaging is configured correctly |
| **Duplicate execution after a crash** | ✅ No with a single instance: work is lost, not replayed | ⚠️ Possible: an interrupted job is picked up again, REActions must be [idempotent](#idempotency) | ⚠️ Possible: same constraint, at every exchange between services |
| **[Scalability](#scalability)** | ⚠️ Limited: duplicated hooks with several [replicas](#replica), unless a database lock is added | ✅ Simple: add workers through configuration | ✅ Fine-grained, service by service |
| **Request performance ([latency](#latency))** | ✅ Excellent | ✅ Excellent | ⚠️ Higher (network calls between services) |
| **[Data consistency](#data-consistency)** | ✅ Simple: one database | ✅ Simple: one database | ❌ Hard: several databases |
| **Debugging** | ✅ Very simple | ✅ Simple | ❌ Hard: [tracing](#tracing) required |
| **Automated testing** | ✅ Simple | ⚠️ Simple, a little more effort for asynchronous code | ❌ Complex: tests across services |
| **Number of application [containers](#container)** | ✅ 1 | ⚠️ 3 (API, scheduler, workers), a single image | ❌ One per service, plus the gateway and the broker |
| **Independent deployment of each part** | ❌ No: everything is redeployed together | ⚠️ Partial: processes restart separately, but share the same code and version | ✅ Yes: each service has its own [deployment](#deployment) cycle |
| **Bug isolation between domains** | ❌ No: a bug can stop the whole backend | ⚠️ Partial: a bug in a [connector](#connector) can crash a worker and delay every workflow, but not the API | ✅ Yes: the bug stays confined to its service |
| **Technology freedom** | ❌ One language and one framework | ❌ One language and one framework | ✅ Technology chosen per service |
| **Adding a [connector](#connector)** | ✅ Simple | ✅ Simple: a single [module](#module) to touch | ⚠️ May touch several services |
| **Parallel work within the team** | ⚠️ Possible, risk of conflicts without organization | ✅ Good: one [module](#module) per member | ⚠️ Very good, at the cost of contracts between services |
| **Attack surface (security)** | ✅ Small | ✅ Small | ⚠️ Larger: internal communications to secure |
| **[Observability](#observability)** | ✅ Simple | ✅ Simple: [logs](#logs) per process, a single history store | ⚠️ Requires dedicated tools |
| **Future evolution** | ⚠️ Extracting background work requires a rework, more or less heavy depending on how the code is organized | ✅ Can be split later if needed, thanks to the [modules](#module) | ⚠️ Already split, boundaries costly to change |
| **Learning value** | ⚠️ Low: few new concepts | ✅ Good: job queues, asynchronous work, idempotency | ✅ High: containers, messaging, tracing, distributed consistency |
| **Catalogue features made easier** | ⚠️ None in particular | ✅ ENG-ASYNC, ENG-RETRY, ENG-EXT, SYS-OBS | ⚠️ SYS-K8S, with much more effort |

[↑ Back to table of contents](#table-of-contents)

---

<a id="part-d"></a>

## D. Conclusion

### The monolith: simple, but too fragile for AREA

It is the fastest solution to get started: one program, one database, no internal network. But AREA relies on [hooks](#hook) that must run permanently and on calls to external services that are sometimes slow. In a monolith, this background work shares the API's process: it can slow it down, a single failure stops everything, and work in progress is lost. FastAPI's asynchronous mode mitigates the first point, not the other two.

> **In one sentence:** the simplest option and enough for a prototype, but fragile for a product that must run on its own.

### The modular monolith with workers: the right balance for AREA

It keeps the simplicity of the monolith (one codebase, one database, simple [transactions](#transaction)) while moving background work into [workers](#worker). The API stays responsive, hooks run with no client open, a crash loses no work, and capacity is added through configuration alone. In return, the team must master the [job queue](#job-queue) and the [scheduler](#scheduler), make REActions [idempotent](#idempotency) since an interrupted job may be replayed, and accept that PostgreSQL and the scheduler remain single points. It also does not allow parts to be deployed or evolved independently.

> **In one sentence:** the best trade-off for AREA, provided its constraints are accepted: idempotency, queue monitoring and discipline between modules.

### Microservices: powerful, but oversized for this project

They bring fine-grained isolation and service-by-service scaling, which are useful in large organizations. For AREA, they would add hard problems (failing network calls, consistency across several databases, tracing across services, many containers) with no measurable benefit at the project's scale, and with a high risk for the deadlines. Their main interest for the team would be educational: these are sought-after skills.

> **In one sentence:** a solution to the problems of large companies, not to those of AREA.

<a id="recommendation"></a>

### Recommendation

> [!IMPORTANT]
> **Modular monolith with workers**, with a [job queue](#job-queue) in PostgreSQL for the MVP.
>
> - The code is organized into [modules](#module) (authentication, services, workflows, hooks, connectors), shared by the API, the [scheduler](#scheduler) and the [workers](#worker).
> - The queue in PostgreSQL avoids an extra technology at the start.
> - **Accepted costs:** three processes to run and monitor, idempotent REActions, a PostgreSQL database holding both the data and the queue, and a single scheduler that must restart automatically if it stops.
> - If the need arises, for example with the ENG-ASYNC feature, the queue can move to a dedicated [broker](#broker). This change will be documented as a decision revision, with its reason and its consequences.

[↑ Back to table of contents](#table-of-contents)

---

*Last updated: 2026-12-04 · Version 1.2.0*
