---
title: "Comparatif des architectures backend : projet AREA"
description: "Définitions, présentation et comparaison du monolithe, du monolithe modulaire avec workers et des microservices pour le serveur d'application AREA."
version: "1.2.0"
date: "2026-12-04"
authors: ["Leroy Antoine"]
lang: "fr"
tags: ["architecture", "monolithe", "monolithe-modulaire", "workers", "microservices", "AREA"]
---

# Comparatif des architectures backend : projet AREA

> [Read this document in English](COMPARISON_EN.md)

| | |
|---|---|
| **Objet** | Comparer trois architectures possibles pour le serveur d'application d'AREA, et expliquer les notions nécessaires pour les comprendre |
| **Stack retenue** | FastAPI (backend) · React (web) · React Native (mobile) · PostgreSQL (base de données) |
| **Architectures comparées** | Monolithe · Monolithe modulaire avec workers · Microservices |
| **Recommandation** | [Monolithe modulaire avec workers](#recommandation) |

---

<a id="sommaire"></a>

## Sommaire

- [A. Définitions et explications](#partie-a)
    - [A.1 Les briques de base](#a1)
    - [A.2 Les architectures](#a2)
    - [A.3 Le travail en arrière-plan](#a3)
    - [A.4 Le vocabulaire d'AREA](#a4)
    - [A.5 Fiabilité et exploitation](#a5)
- [B. Architectures](#partie-b)
    - [1. Monolithe](#b1)
    - [2. Monolithe modulaire avec workers](#b2)
    - [3. Microservices](#b3)
- [C. Tableau comparatif](#partie-c)
- [D. Conclusion](#partie-d)

---

<a id="partie-a"></a>

## A. Définitions et explications

Chaque notion est expliquée simplement, souvent avec une image. Dans la suite du document, chaque terme en lien renvoie à sa définition ici.

**Index alphabétique :** [Action](#action) · [API](#api) · [API Gateway](#api-gateway) · [Architecture logicielle](#architecture-logicielle) · [Base de données](#base-de-donnees) · [Broker](#broker) · [Client](#client) · [Cohérence des données](#coherence) · [Connecteur](#connecteur) · [Conteneur](#conteneur) · [Couplage](#couplage) · [Dead letter](#dead-letter) · [Déploiement](#deploiement) · [Docker Compose](#docker-compose) · [File de tâches (queue)](#file-de-taches) · [Hook](#hook) · [Idempotence](#idempotence) · [Latence](#latence) · [Logs](#logs) · [Microservice](#microservice) · [Module](#module) · [Monolithe](#monolithe) · [Monolithe modulaire](#monolithe-modulaire) · [Montée en charge (scalabilité)](#montee-en-charge) · [Observabilité](#observabilite) · [Point de défaillance unique (SPOF)](#spof) · [Polling](#polling) · [Processus](#processus) · [REAction](#reaction) · [Relance (retry)](#relance) · [Réplique](#replique) · [Requête HTTP](#requete-http) · [Scheduler (planificateur)](#scheduler) · [Serveur (backend)](#serveur) · [Synchrone et asynchrone](#synchrone-asynchrone) · [Tâche (job)](#tache) · [Timeout](#timeout) · [Traçage](#tracage) · [Transaction](#transaction) · [Webhook](#webhook) · [Worker](#worker) · [Workflow (AREA)](#workflow)

<a id="a1"></a>

### A.1 Les briques de base

<a id="client"></a>

#### Client

L'application avec laquelle l'utilisateur interagit : ici, le site web React et l'application mobile React Native. Un client n'a pas de logique métier : il affiche des données et envoie les actions de l'utilisateur au [serveur](#serveur).

> **En image :** le client, c'est la télécommande. Elle n'a pas d'intelligence propre, elle envoie des ordres à la télévision.

<a id="serveur"></a>

#### Serveur (backend)

Le programme qui contient la logique métier et les données. Il reçoit les demandes des [clients](#client), les traite et renvoie une réponse. Dans AREA, c'est l'application FastAPI.

<a id="api"></a>

#### API

Le « menu » que le [serveur](#serveur) propose aux [clients](#client) : la liste des opérations possibles (se connecter, créer une AREA, lister les services…) et la forme exacte des données à envoyer et à recevoir. Dans AREA, l'API est décrite par une spécification OpenAPI, qui sert de contrat entre le backend et les clients.

> **En image :** au restaurant, le menu dit ce que tu peux commander et sous quelle forme. Tu ne vas pas en cuisine, tu passes par le menu.

<a id="requete-http"></a>

#### Requête HTTP

Un message envoyé par un [client](#client) au [serveur](#serveur) pour utiliser l'[API](#api), par exemple `POST /login`. Le serveur répond avec un code (200 si tout va bien, 401 si non autorisé, 500 en cas d'erreur…) et des données.

<a id="processus"></a>

#### Processus

Un programme en cours d'exécution. Le même code peut être lancé plusieurs fois, sous forme de plusieurs processus indépendants : si l'un plante, les autres continuent.

> **En image :** une recette est le code ; chaque cuisinier qui la prépare en même temps est un processus.

<a id="conteneur"></a>

#### Conteneur

Une « boîte » isolée (créée avec Docker) qui contient un [processus](#processus) et tout ce dont il a besoin pour tourner : le langage, les bibliothèques, la configuration. Un conteneur fonctionne de la même façon sur n'importe quelle machine.

<a id="docker-compose"></a>

#### Docker Compose

Un outil qui décrit dans un seul fichier (`docker-compose.yml`) tous les [conteneurs](#conteneur) d'un projet et la façon dont ils communiquent, puis les lance tous avec une seule commande. Le sujet d'AREA l'impose pour construire et lancer le produit.

<a id="base-de-donnees"></a>

#### Base de données

Le programme qui stocke les données de façon durable : utilisateurs, AREA, tokens, historique. Dans AREA, c'est PostgreSQL.

<a id="transaction"></a>

#### Transaction

Un groupe d'opérations sur la [base de données](#base-de-donnees) qui réussissent **toutes** ou échouent **toutes**. Il n'y a jamais d'état intermédiaire.

> **En image :** un virement bancaire. On ne débite pas un compte sans créditer l'autre : soit les deux se font, soit aucun.

<a id="a2"></a>

### A.2 Les architectures

<a id="architecture-logicielle"></a>

#### Architecture logicielle

La façon dont un logiciel est découpé en morceaux, et dont ces morceaux communiquent. Elle décide de ce qui est facile ou difficile à faire ensuite : ajouter une fonctionnalité, supporter plus d'utilisateurs, survivre à une panne.

<a id="monolithe"></a>

#### Monolithe

Une application dont tout le backend forme **un seul programme** : un seul code et un seul [déploiement](#deploiement). Toutes ses parties s'exécutent ensemble, dans le même [processus](#processus) (ou dans plusieurs copies identiques de ce processus), et s'appellent directement, comme de simples fonctions.

> **En image :** un restaurant où une seule personne prend les commandes, cuisine et fait la vaisselle.

<a id="module"></a>

#### Module

Une partie du code qui regroupe tout ce qui concerne un même sujet (l'authentification, les workflows, les connecteurs…) et qui n'expose aux autres parties qu'une interface claire. Le reste de son fonctionnement est caché.

> **En image :** un tiroir étiqueté. On sait ce qu'il contient sans devoir fouiller dedans.

<a id="monolithe-modulaire"></a>

#### Monolithe modulaire

Un [monolithe](#monolithe) dont le code est rangé en [modules](#module) bien séparés, avec des règles claires sur qui a le droit d'appeler qui. C'est toujours un seul code et un seul déploiement, mais organisé comme s'il pouvait un jour être découpé.

<a id="microservice"></a>

#### Microservice

Une petite application indépendante qui s'occupe d'**un seul domaine** (l'authentification, par exemple). Elle a son propre code, son propre [conteneur](#conteneur) et souvent sa propre [base de données](#base-de-donnees). Une architecture en microservices assemble plusieurs de ces applications, qui communiquent **par le réseau**.

> **En image :** une galerie marchande. Chaque boutique est indépendante, avec son personnel et son stock, et elles communiquent par téléphone.

<a id="couplage"></a>

#### Couplage

Le degré de dépendance entre deux parties du logiciel. Un couplage **fort** signifie qu'en modifier une oblige à modifier l'autre ; un couplage **faible** permet de les faire évoluer séparément. Une bonne [architecture](#architecture-logicielle) cherche un couplage faible.

<a id="api-gateway"></a>

#### API Gateway

Dans une architecture en [microservices](#microservice), le point d'entrée unique qui reçoit toutes les [requêtes](#requete-http) des [clients](#client) et les redirige vers le bon service.

> **En image :** l'accueil de la galerie marchande, qui t'indique dans quelle boutique aller.

<a id="a3"></a>

### A.3 Le travail en arrière-plan

<a id="synchrone-asynchrone"></a>

#### Synchrone et asynchrone

- **Synchrone :** on fait la tâche **pendant** que le demandeur attend, et on lui répond quand c'est fini.
- **Asynchrone :** on note la tâche, on répond tout de suite au demandeur (« c'est pris en compte »), et on fait le travail plus tard, en arrière-plan.

> **En image :** un appel téléphonique est synchrone (tu attends la réponse en ligne) ; un courrier est asynchrone (tu l'envoies et tu passes à autre chose).

<a id="tache"></a>

#### Tâche (job)

Une unité de travail à exécuter en arrière-plan, décrite par des données : par exemple « vérifier les nouveaux mails de l'utilisateur 12 » ou « exécuter le workflow 7 avec ces données ».

<a id="file-de-taches"></a>

#### File de tâches (queue)

Une liste d'attente où l'on dépose des [tâches](#tache), et où des [workers](#worker) viennent les prendre dans l'ordre. Les tâches y restent tant qu'elles ne sont pas terminées : un crash ne les fait pas disparaître. Elle peut être une simple table dans PostgreSQL, ou un outil dédié (un [broker](#broker)).

> **En image :** les tickets de commande accrochés entre la salle et la cuisine d'un restaurant.

<a id="broker"></a>

#### Broker

Un logiciel spécialisé dans la gestion des [files de tâches](#file-de-taches) ou des messages, comme Redis ou RabbitMQ. Il apporte des fonctions prêtes à l'emploi (priorités, délais, [relances](#relance), supervision), mais c'est un [conteneur](#conteneur) et une technologie de plus à maîtriser.

<a id="worker"></a>

#### Worker

Un [processus](#processus) séparé de l'[API](#api), qui ne répond pas aux utilisateurs. Il prend des [tâches](#tache) dans la [file](#file-de-taches) et les exécute en arrière-plan. On peut en lancer plusieurs pour traiter plus de travail en parallèle.

> **En image :** l'API est le serveur en salle, qui prend les commandes et revient tout de suite vers les clients ; le worker est la cuisine, qui prépare les plats à son rythme.

<a id="scheduler"></a>

#### Scheduler (planificateur)

Un [processus](#processus) qui déclenche des actions à des moments précis ou à intervalle régulier. Dans AREA, il dépose régulièrement dans la [file](#file-de-taches) les vérifications de [hooks](#hook) à faire. Il doit être **unique**, sinon chaque tâche serait programmée plusieurs fois.

> **En image :** un réveil, ou un agenda qui rappelle « il est l'heure de vérifier le courrier ».

<a id="a4"></a>

### A.4 Le vocabulaire d'AREA

<a id="action"></a>

#### Action

Un événement qui se produit dans un service externe et que le produit doit détecter : un mail reçu, un fichier ajouté, une issue créée.

<a id="reaction"></a>

#### REAction

Une tâche que le produit exécute dans un service externe en réponse à une [Action](#action) : envoyer un message, créer un fichier, mettre à jour une ligne.

<a id="workflow"></a>

#### Workflow (AREA)

Une chaîne de nœuds créée par l'utilisateur : une [Action](#action) déclencheuse, puis une ou plusieurs [REActions](#reaction), avec éventuellement une condition. Une AREA est le workflow le plus simple : une Action reliée à une REAction. Un workflow est une **donnée** stockée en [base](#base-de-donnees), pas un programme.

<a id="hook"></a>

#### Hook

Le mécanisme qui **détecte** qu'une [Action](#action) s'est produite et déclenche le [workflow](#workflow) correspondant, même si aucun [client](#client) n'est ouvert. Un hook fonctionne par [polling](#polling) ou par [webhook](#webhook). Il doit éviter de traiter plusieurs fois le même événement.

> **En image :** un guetteur qui surveille et donne l'alerte quand quelque chose arrive.

<a id="polling"></a>

#### Polling

Une façon de faire fonctionner un [hook](#hook) : interroger le service externe **à intervalle régulier** pour demander s'il y a du nouveau (« as-tu de nouveaux mails depuis 14 h 02 ? »).

> **En image :** aller vérifier sa boîte aux lettres toutes les heures.

<a id="webhook"></a>

#### Webhook

L'autre façon de faire fonctionner un [hook](#hook) : c'est le service externe qui **prévient** le serveur en lui envoyant une [requête](#requete-http) dès qu'un événement se produit. Plus réactif que le [polling](#polling), mais le serveur doit être joignable depuis internet, ce qui n'est pas le cas d'un serveur local.

> **En image :** le facteur qui sonne à la porte quand il y a un colis.

<a id="connecteur"></a>

#### Connecteur

Le code qui permet au produit de travailler avec un service externe (Gmail, Discord, GitHub…). Il décrit les [Actions](#action) et [REActions](#reaction) disponibles, leurs paramètres, et contient les appels réels à l'API du service.

<a id="a5"></a>

### A.5 Fiabilité et exploitation

<a id="latence"></a>

#### Latence

Le temps entre l'envoi d'une [requête](#requete-http) et la réception de la réponse. Un appel de fonction dans le même programme prend quelques nanosecondes ; un appel par le réseau entre deux [conteneurs](#conteneur), quelques millisecondes ; un appel à une API externe comme Gmail, souvent plusieurs centaines de millisecondes.

<a id="timeout"></a>

#### Timeout

Le temps maximum qu'on accepte d'attendre une réponse. Au-delà, on abandonne et on considère l'appel comme échoué, au lieu d'attendre indéfiniment.

<a id="spof"></a>

#### Point de défaillance unique (SPOF)

Une partie du système dont la panne arrête **tout** le système. Une bonne [architecture](#architecture-logicielle) en réduit le nombre.

> **En image :** la seule route qui mène à un village. Si elle est coupée, plus personne ne passe.

<a id="relance"></a>

#### Relance (retry)

Réessayer automatiquement une opération qui a échoué à cause d'une erreur passagère, un nombre limité de fois, en général avec des délais croissants entre les essais.

<a id="idempotence"></a>

#### Idempotence

La propriété d'une opération qui produit **le même résultat**, qu'on l'exécute une fois ou plusieurs fois. Elle rend les [relances](#relance) sans danger : on ne poste pas trois fois le même message parce qu'on a réessayé trois fois.

> **En image :** appuyer plusieurs fois sur le bouton d'appel d'un ascenseur. L'ascenseur ne vient qu'une fois.

<a id="dead-letter"></a>

#### Dead letter

Un stockage où l'on range les [tâches](#tache) qui ont échoué même après toutes leurs [relances](#relance), pour pouvoir les inspecter et les rejouer plus tard au lieu de les perdre.

> **En image :** le service des lettres non distribuées de la Poste.

<a id="coherence"></a>

#### Cohérence des données

Le fait que les données restent justes et compatibles entre elles. Avec une seule [base de données](#base-de-donnees), les [transactions](#transaction) la garantissent facilement. Avec plusieurs bases, il faut la synchroniser soi-même, ce qui est difficile.

<a id="montee-en-charge"></a>

#### Montée en charge (scalabilité)

La capacité d'un système à supporter plus de travail ou d'utilisateurs, en ajoutant des ressources : une machine plus puissante, ou plusieurs [répliques](#replique) d'un même [processus](#processus).

<a id="replique"></a>

#### Réplique

Une copie supplémentaire d'un [processus](#processus) qui fait le même travail que l'original, pour partager la charge ou prendre le relais en cas de panne.

<a id="logs"></a>

#### Logs

Le journal de ce que fait un programme : les requêtes reçues, les erreurs, les événements importants. C'est la première chose qu'on consulte en cas de problème.

<a id="tracage"></a>

#### Traçage

Le fait de suivre le chemin complet d'une même demande à travers plusieurs [processus](#processus) ou services, grâce à un identifiant commun. Indispensable quand une requête traverse plusieurs [microservices](#microservice).

<a id="observabilite"></a>

#### Observabilité

La capacité à comprendre ce qui se passe dans le système depuis l'extérieur, grâce aux [logs](#logs), aux métriques (nombre d'exécutions, taux d'échec, durées) et au [traçage](#tracage).

<a id="deploiement"></a>

#### Déploiement

L'action de construire et de lancer une version du logiciel dans son environnement. Dans AREA, il se fait avec [Docker Compose](#docker-compose).

[↑ Retour au sommaire](#sommaire)

---

<a id="partie-b"></a>

## B. Architectures

<a id="b1"></a>

### 1. Monolithe

#### 1.A Définition

Un [monolithe](#monolithe) regroupe tout le backend dans **un seul programme**, lancé dans **un seul [processus](#processus)** : l'[API](#api), les [hooks](#hook), l'exécution des [workflows](#workflow) et les [connecteurs](#connecteur) vivent ensemble.

#### 1.B Explication

```mermaid
flowchart TB
    W["Web (React)"] & M["Mobile (React Native)"] -->|HTTP| APP
    subgraph APP["Application FastAPI : un seul processus"]
        direction TB
        A1["Authentification · Services · AREA"]
        A2["Hooks (boucle en arrière-plan)"]
        A3["Exécution des workflows · Connecteurs"]
    end
    APP --> DB[("PostgreSQL")]
```

Concrètement, dans AREA :

1. Les [clients](#client) envoient leurs [requêtes](#requete-http) à l'application FastAPI, qui les traite.
2. Dans le **même** processus, une boucle tourne en arrière-plan pour faire le [polling](#polling) des [hooks](#hook).
3. Quand un hook détecte une [Action](#action), le même processus exécute le [workflow](#workflow) : il appelle les services externes pour chaque [REAction](#reaction).

C'est l'architecture la plus simple à démarrer. Son point faible est que **tout partage le même processus** : le travail de fond et les réponses aux utilisateurs se font concurrence, et une panne arrête tout.

> [!WARNING]
> FastAPI propose des `BackgroundTasks`, qui s'exécutent après l'envoi de la réponse. Elles tournent dans le même processus que l'API : elles sont perdues si l'API redémarre, et ne s'exécutent jamais si aucune requête n'arrive. Elles ne peuvent donc pas faire tourner des hooks.

#### 1.C Avantages et inconvénients

| Avantages | Inconvénients |
|---|---|
| Très simple à mettre en place et à comprendre | Le [processus](#processus) unique est un [point de défaillance unique](#spof) : un crash coupe l'API **et** les hooks |
| Un seul [conteneur](#conteneur) applicatif à lancer | Le travail en cours est perdu en cas de crash, sauf à le persister en base, ce qui revient à construire une [file de tâches](#file-de-taches) et rapproche de l'option 2 |
| Appels internes instantanés, aucune [latence](#latence) réseau | Un service externe lent peut ralentir les réponses aux utilisateurs si le code utilise des appels bloquants, ou si le travail de fond sature le processus. Le mode asynchrone de FastAPI limite ce risque sans le supprimer |
| Une seule [base](#base-de-donnees), [cohérence](#coherence) garantie par les [transactions](#transaction) | La [montée en charge](#montee-en-charge) pose problème : avec deux [répliques](#replique), chaque hook tourne en double, sauf à ajouter un verrou en base pour qu'une seule réplique s'en charge |
| Débogage facile : un seul programme, des [logs](#logs) au même endroit | Le code tend à devenir désordonné sans règle de découpage, avec un [couplage](#couplage) fort |
| Aucune technologie ni notion nouvelle au-delà de FastAPI et PostgreSQL | Tout est redéployé à chaque modification, même mineure |

[↑ Retour au sommaire](#sommaire)

---

<a id="b2"></a>

### 2. Monolithe modulaire avec workers

> [!NOTE]
> **Nom de l'architecture :** il n'existe pas de nom unique. On parle de **monolithe modulaire** pour l'organisation du code, et de modèle **API + workers** (aussi appelé **web + worker**) pour le découpage en processus. Cette architecture combine les deux.

#### 2.A Définition

Un **seul code**, organisé en [modules](#module) comme un [monolithe modulaire](#monolithe-modulaire), mais lancé sous forme de **plusieurs [processus](#processus) spécialisés** : l'[API](#api) répond aux [clients](#client), un [scheduler](#scheduler) planifie le travail de fond, et des [workers](#worker) l'exécutent. Ces processus communiquent par une [file de tâches](#file-de-taches).

#### 2.B Explication

```mermaid
flowchart TB
    W["Web (React)"] & M["Mobile (React Native)"] -->|HTTP| API["<b>API FastAPI</b><br/>répond aux clients, valide<br/>et enregistre les AREA"]
    API --> DB[("<b>PostgreSQL</b><br/>données + file de tâches")]
    S["<b>Scheduler (unique)</b><br/>dépose les vérifications<br/>de hooks dans la file"] <--> DB
    DB -->|les workers prennent les tâches| WK["<b>Worker(s) ×N</b><br/>exécutent les hooks et les workflows"]
    WK -->|appels| EXT["Gmail, Discord…"]
```

**Le rôle de chaque processus :**

| Processus | Rôle | Nombre |
|---|---|---|
| API FastAPI | Authentification, OAuth, catalogue des services, création et validation des [workflows](#workflow), lecture de l'historique. Aucun appel long vers les services externes pendant une [requête](#requete-http) utilisateur | 1 ou plus |
| [Scheduler](#scheduler) | Regarde en [base](#base-de-donnees) quels [hooks](#hook) doivent être vérifiés et dépose les [tâches](#tache) correspondantes dans la [file](#file-de-taches) | **Exactement 1** |
| [Workers](#worker) | Prennent les tâches, font le [polling](#polling) des hooks, exécutent les workflows, enregistrent l'historique | 1 ou plus, selon la configuration |

**Le parcours d'une AREA, étape par étape :**

1. L'utilisateur crée une AREA depuis le web. L'API la valide et l'enregistre en base.
2. Toutes les minutes, le [scheduler](#scheduler) dépose dans la [file](#file-de-taches) une tâche « vérifier le hook de cette AREA ».
3. Un [worker](#worker) prend la tâche et interroge le service externe ([polling](#polling)).
4. S'il détecte une [Action](#action), il exécute le [workflow](#workflow) : condition, puis [REActions](#reaction).
5. Il enregistre le résultat dans l'historique, que le web et le mobile consultent via l'API.

**La file de tâches, deux options :**

| Option | Principe | Avantages | Inconvénients |
|---|---|---|---|
| **Table PostgreSQL** | Les [tâches](#tache) sont des lignes d'une table. La requête `SELECT ... FOR UPDATE SKIP LOCKED` garantit que deux [workers](#worker) ne prennent jamais la même | Rien à installer, [transactionnel](#transaction) avec les données du produit | Fonctions avancées ([relances](#relance), délais, supervision) à écrire soi-même |
| **[Broker](#broker) dédié** (Redis avec ARQ, Dramatiq, Celery ou Taskiq) | Un logiciel spécialisé gère la file | Fonctions avancées prêtes à l'emploi, outillage de supervision | Un [conteneur](#conteneur) et une technologie de plus |

**Un seul code, plusieurs points d'entrée.** Les [modules](#module) sont partagés par tous les processus ; seul le point de démarrage change :

```text
backend/
├── app/
│   ├── modules/
│   │   ├── auth/          ← comptes, OIDC, OAuth des services
│   │   ├── services/      ← catalogue, abonnements
│   │   ├── workflows/     ← modèle, validation, moteur d'exécution
│   │   ├── hooks/         ← détection des Actions
│   │   └── connectors/    ← un dossier par service externe
│   ├── api.py             ← point d'entrée de l'API
│   ├── scheduler.py       ← point d'entrée du scheduler
│   └── worker.py          ← point d'entrée des workers
└── Dockerfile             ← une seule image pour les trois
```

Dans [Docker Compose](#docker-compose), l'API, le scheduler et les workers sont trois services qui utilisent **la même image**, avec des commandes de démarrage différentes. Un [connecteur](#connecteur) est donc écrit une seule fois : l'API utilise sa description (pour le catalogue et la validation), les workers utilisent son exécution.

#### 2.C Avantages et inconvénients

| Avantages | Inconvénients |
|---|---|
| Les [hooks](#hook) tournent en continu, indépendamment de l'API, même sans [client](#client) ouvert | Plus de pièces qu'un [monolithe](#monolithe) simple : trois [processus](#processus) et une [file de tâches](#file-de-taches) à concevoir |
| Un service externe lent n'occupe que les [workers](#worker) : l'API reste réactive | Si tous les workers attendent un service externe lent, les autres workflows prennent du retard : il faut des [timeouts](#timeout) et assez de workers |
| Un worker qui plante ne coupe pas l'API, et ses [tâches](#tache) restent dans la file | Une tâche interrompue par un crash est reprise, et peut donc être exécutée deux fois : les REActions doivent être [idempotentes](#idempotence) |
| [Montée en charge](#montee-en-charge) simple : on ajoute des workers par configuration | Le [scheduler](#scheduler) doit rester unique, et il est un [point de défaillance unique](#spof) pour le travail de fond : s'il s'arrête, plus aucun hook n'est programmé, même si l'API fonctionne |
| Une seule [base](#base-de-donnees) : la [cohérence](#coherence) reste simple | PostgreSQL devient le point central : il porte les données et la file. S'il tombe, tout s'arrête, et la file lui ajoute de la charge (interrogation régulière par les workers) |
| Un seul code organisé en [modules](#module) : [couplage](#couplage) maîtrisé, facile à comprendre pour toute l'équipe | Les frontières entre modules ne sont pas imposées par le langage : sans règles vérifiées, le code dérive vers un couplage fort |
| Prépare directement les features ENG-ASYNC, ENG-RETRY ([relances](#relance) et [dead letter](#dead-letter)) et SYS-OBS du catalogue | L'API, le scheduler et les workers partagent la même image : une modification d'un module impose de les redéployer ensemble |
|  | Les erreurs survenues dans les workers ne sont pas visibles par l'utilisateur sans historique d'exécution |
|  | Le travail [asynchrone](#synchrone-asynchrone) est un peu plus difficile à tester et à déboguer que du code synchrone |

[↑ Retour au sommaire](#sommaire)

---

<a id="b3"></a>

### 3. Microservices

#### 3.A Définition

Le backend est découpé en plusieurs [microservices](#microservice), chacun responsable d'un domaine, avec son propre code, son propre [conteneur](#conteneur) et souvent sa propre [base de données](#base-de-donnees). Ils communiquent **par le réseau**, en [requêtes HTTP](#requete-http) ou par messages via un [broker](#broker). Une [API Gateway](#api-gateway) sert de point d'entrée aux [clients](#client).

#### 3.B Explication

```mermaid
flowchart TB
    W["Web (React)"] & M["Mobile (React Native)"] --> GW["API Gateway"]
    GW --> AUTH["Service Auth"] & SVC["Service Services"] & WF["Service Workflows"]
    AUTH --> DB1[("Base 1")]
    SVC --> DB2[("Base 2")]
    WF --> DB3[("Base 3")]
    WF -->|messages| BR["Broker (Redis)"]
    BR --> HK["Service Hooks"]
```

Concrètement, dans AREA :

1. Le [client](#client) envoie sa [requête](#requete-http) à l'[API Gateway](#api-gateway), qui la transmet au bon service.
2. Pour créer une AREA, le service Workflows doit **interroger par le réseau** le service Auth (l'utilisateur est-il connecté ?) et le service Services (l'utilisateur est-il abonné à Gmail ?).
3. Chaque service a ses propres données. Si un utilisateur supprime son compte, il faut prévenir **tous** les services concernés, sans [transaction](#transaction) commune pour garantir que tout est fait.
4. Une même action utilisateur traverse plusieurs services : pour comprendre une erreur, il faut un [traçage](#tracage) entre eux.

Chaque appel entre services ajoute de la [latence](#latence) et un risque d'échec : il faut des [timeouts](#timeout), des [relances](#relance) et de l'[idempotence](#idempotence) **à l'intérieur même** du backend, et pas seulement vers les services externes.

#### 3.C Avantages et inconvénients

| Avantages | Inconvénients |
|---|---|
| Une panne est isolée à un seul service | Chaque appel réseau entre services peut échouer : nombreux nouveaux cas d'erreur à gérer |
| [Montée en charge](#montee-en-charge) fine : on ne duplique que le service surchargé | [Latence](#latence) plus élevée : une requête traverse plusieurs services |
| Chaque service peut évoluer et être [déployé](#deploiement) séparément | [Cohérence des données](#coherence) difficile entre plusieurs bases, sans [transaction](#transaction) commune |
| Adapté aux grandes organisations où chaque équipe possède un service | Débogage difficile : il faut un [traçage](#tracage) entre services et une [observabilité](#observabilite) avancée |
| Possibilité d'utiliser une technologie différente par service | Beaucoup de [conteneurs](#conteneur) à configurer, sécuriser et lancer |
| Forte valeur d'apprentissage : compétences recherchées (conteneurs, messagerie, traçage) | Courbe d'apprentissage élevée pour une équipe qui n'en a jamais fait |
| | Découper trop tôt fige des frontières entre services qui seront coûteuses à changer |

[↑ Retour au sommaire](#sommaire)

---

<a id="partie-c"></a>

## C. Tableau comparatif

Évaluation dans le contexte d'AREA : une équipe étudiante, quelques semaines de développement, un MVP à quatre semaines, et quelques utilisateurs pendant les démonstrations.

**Légende :** ✅ favorable, sans réserve · ⚠️ mitigé ou sous condition · ❌ défavorable. Chaque icône résume le texte de sa case.

| Critère | Monolithe | Monolithe modulaire + workers | Microservices |
|---|---|---|---|
| **Complexité de mise en place** | ✅ Très faible | ⚠️ Faible à moyenne | ❌ Élevée |
| **Courbe d'apprentissage pour l'équipe** | ✅ Faible | ✅ Faible : seuls le [worker](#worker) et la [file](#file-de-taches) sont nouveaux | ❌ Élevée |
| **Temps pour atteindre le MVP** | ✅ Court | ⚠️ Court à moyen | ❌ Long |
| **[Hooks](#hook) sans client ouvert** | ⚠️ Possible, mais fragile (dans le processus de l'API) | ✅ Natif ([scheduler](#scheduler) + workers) | ✅ Natif (service dédié) |
| **Isolation de l'API face à un service externe lent** | ⚠️ Partielle : l'asynchrone de FastAPI aide, mais un appel bloquant ou un pic de travail de fond ralentit l'API | ✅ Oui : seuls les workers attendent | ✅ Oui |
| **Saturation du travail de fond** | ❌ Partagée avec l'API | ⚠️ Des workers tous occupés retardent les autres workflows : ajouter des workers et des [timeouts](#timeout) | ⚠️ Même risque à l'intérieur du service concerné |
| **Résistance aux pannes** | ❌ Faible : [point de défaillance unique](#spof) | ⚠️ Bonne pour l'API, mais la base et le scheduler restent des points de défaillance uniques | ⚠️ Bonne en théorie, mais beaucoup de nouveaux cas d'échec réseau |
| **Perte de travail en cas de crash** | ❌ Oui, sauf à persister le travail en base | ✅ Non : les [tâches](#tache) restent dans la file | ⚠️ Non, si la messagerie est bien configurée |
| **Exécution en double après un crash** | ✅ Non avec une seule instance : le travail est perdu, pas rejoué | ⚠️ Possible : une tâche interrompue est reprise, les REActions doivent être [idempotentes](#idempotence) | ⚠️ Possible : même contrainte, à chaque échange entre services |
| **[Montée en charge](#montee-en-charge)** | ⚠️ Limitée : hooks en double avec plusieurs [répliques](#replique), sauf verrou en base | ✅ Simple : ajout de workers par configuration | ✅ Fine, service par service |
| **Performance d'une requête ([latence](#latence))** | ✅ Excellente | ✅ Excellente | ⚠️ Plus élevée (appels réseau entre services) |
| **[Cohérence des données](#coherence)** | ✅ Simple : une base | ✅ Simple : une base | ❌ Difficile : plusieurs bases |
| **Débogage** | ✅ Très simple | ✅ Simple | ❌ Difficile : [traçage](#tracage) nécessaire |
| **Tests automatisés** | ✅ Simples | ⚠️ Simples, un peu plus d'effort pour le code asynchrone | ❌ Complexes : tests entre services |
| **Nombre de [conteneurs](#conteneur) applicatifs** | ✅ 1 | ⚠️ 3 (API, scheduler, workers), une seule image | ❌ Un par service, plus la gateway et le broker |
| **Déploiement indépendant de chaque partie** | ❌ Non : tout est redéployé ensemble | ⚠️ Partiel : les processus redémarrent séparément, mais partagent le même code et la même version | ✅ Oui : chaque service a son propre cycle de [déploiement](#deploiement) |
| **Isolation d'un bug entre domaines** | ❌ Non : un bug peut arrêter tout le backend | ⚠️ Partielle : un bug dans un [connecteur](#connecteur) peut faire planter un worker et retarder tous les workflows, mais pas l'API | ✅ Oui : le bug reste confiné à son service |
| **Liberté technologique** | ❌ Un seul langage et un seul framework | ❌ Un seul langage et un seul framework | ✅ Technologie choisie service par service |
| **Ajout d'un [connecteur](#connecteur)** | ✅ Simple | ✅ Simple : un seul [module](#module) à toucher | ⚠️ Peut toucher plusieurs services |
| **Travail en parallèle dans l'équipe** | ⚠️ Possible, risque de conflits sans organisation | ✅ Bon : un [module](#module) par membre | ⚠️ Très bon, mais au prix de contrats entre services |
| **Surface d'attaque (sécurité)** | ✅ Réduite | ✅ Réduite | ⚠️ Plus grande : communications internes à sécuriser |
| **[Observabilité](#observabilite)** | ✅ Simple | ✅ Simple : [logs](#logs) par processus, une seule base d'historique | ⚠️ Exige des outils dédiés |
| **Évolution future** | ⚠️ Extraire le travail de fond demande une refonte, plus ou moins lourde selon l'organisation du code | ✅ Peut être découpé plus tard si besoin, grâce aux [modules](#module) | ⚠️ Déjà découpé, frontières coûteuses à modifier |
| **Valeur d'apprentissage** | ⚠️ Faible : peu de notions nouvelles | ✅ Bonne : files de tâches, travail asynchrone, idempotence | ✅ Élevée : conteneurs, messagerie, traçage, cohérence distribuée |
| **Features du catalogue facilitées** | ⚠️ Aucune en particulier | ✅ ENG-ASYNC, ENG-RETRY, ENG-EXT, SYS-OBS | ⚠️ SYS-K8S, avec beaucoup plus d'effort |

[↑ Retour au sommaire](#sommaire)

---

<a id="partie-d"></a>

## D. Conclusion

### Le monolithe : simple, mais trop fragile pour AREA

C'est la solution la plus rapide à démarrer : un seul programme, une seule base, aucun réseau interne. Mais AREA repose sur des [hooks](#hook) qui doivent tourner en permanence et sur des appels à des services externes parfois lents. Dans un monolithe, ce travail de fond partage le processus de l'API : il peut la ralentir, une panne arrête tout, et le travail en cours est perdu. Le mode asynchrone de FastAPI atténue le premier point, pas les deux autres.

> **En une phrase :** le plus simple et suffisant pour un prototype, mais fragile pour un produit qui doit tourner tout seul.

### Le monolithe modulaire avec workers : le bon équilibre pour AREA

Il garde la simplicité du monolithe (un seul code, une seule base, des [transactions](#transaction) simples) tout en séparant le travail de fond dans des [workers](#worker). L'API reste réactive, les hooks tournent sans client ouvert, un crash ne fait pas perdre de travail, et on ajoute de la capacité par simple configuration. En contrepartie, il faut maîtriser la [file de tâches](#file-de-taches) et le [scheduler](#scheduler), rendre les REActions [idempotentes](#idempotence) puisqu'une tâche interrompue peut être rejouée, et accepter que PostgreSQL et le scheduler restent des points uniques. Il ne permet pas non plus de déployer ni de faire évoluer les parties indépendamment.

> **En une phrase :** le meilleur compromis pour AREA, à condition d'en assumer les contraintes : idempotence, surveillance de la file et discipline entre modules.

### Les microservices : puissants, mais surdimensionnés pour ce projet

Ils apportent une isolation fine et une montée en charge service par service, utiles dans les grandes organisations. Pour AREA, ils ajouteraient des problèmes difficiles (appels réseau qui échouent, cohérence entre plusieurs bases, traçage entre services, nombreux conteneurs) sans bénéfice mesurable à l'échelle du projet, et avec un risque fort sur les délais. Leur principal intérêt pour l'équipe serait pédagogique : ce sont des compétences recherchées.

> **En une phrase :** une solution aux problèmes des grandes entreprises, pas à ceux d'AREA.

<a id="recommandation"></a>

### Recommandation

> [!IMPORTANT]
> **Monolithe modulaire avec workers**, avec une [file de tâches](#file-de-taches) dans PostgreSQL pour le MVP.
>
> - Le code est organisé en [modules](#module) (authentification, services, workflows, hooks, connecteurs), partagés par l'API, le [scheduler](#scheduler) et les [workers](#worker).
> - La file dans PostgreSQL évite une technologie supplémentaire au démarrage.
> - **Coûts acceptés :** trois processus à lancer et surveiller, des REActions idempotentes, une base PostgreSQL qui porte à la fois les données et la file, et un scheduler unique à redémarrer automatiquement en cas d'arrêt.
> - Si le besoin apparaît, par exemple avec la feature ENG-ASYNC, la file pourra passer à un [broker](#broker) dédié. Ce changement sera documenté comme une révision de décision, avec sa raison et ses conséquences.

[↑ Retour au sommaire](#sommaire)

---

*Dernière mise à jour : 2026-12-04 · Version 1.2.0*
