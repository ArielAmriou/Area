# [Spike] Backend Rust (Axum) - viabilité pour AREA

| | |
|---|---|
| **Auteur** | Leroy Antoine |
| **Date** | 29 novembre 2026 |
| **Code** | `spikes/backend/rustSpike/spike` |
| **Time-box** | 2 h : **réalisé en 1 h 30** |
| **Statut** | Terminé |
| **Recommandation** | Go conditionnel (décision finale après le spike Django) |

---

## 1. Cadrage

### Question
Rust, avec le framework Axum, permet-il de développer rapidement et proprement le serveur d'application d'AREA ?

### Contexte
Ce spike alimente le document de choix technologique back-end (Milestone 1 - Plan). Il sera comparé à un spike Django réalisé avec **le même périmètre, les mêmes critères et le même time-box**.

Point de départ : aucune expérience préalable de Rust. Expérience back-end limitée à JavaScript (Express).

### Périmètre
Trois objectifs, sans base de données :
1. une route de santé ;
2. un appel à une API externe ;
3. une route de login avec hachage du mot de passe.

### Critères d'acceptation
- [x] `GET /health` renvoie `200` et `{"status": "ok"}`
- [x] `GET /pull` appelle une API externe (JSONPlaceholder) et renvoie son résultat dans un JSON
- [x] `POST /login` vérifie un mot de passe haché avec Argon2 : `200` si correct, `401` sinon

> **Ajustement de périmètre :** l'objectif initial prévoyait un login avec `username` et `password`. En l'absence de base de données, il a été réduit à la vérification du seul mot de passe. Le body attendu est une chaîne JSON (`"12345"`), et non un objet. Le spike Django devra appliquer le même périmètre pour que la comparaison reste valable.

---

## 2. Stack testée

| Composant | Crate | Version | Rôle |
|---|---|---|---|
| Langage | Rust | édition 2024 | - |
| Framework web | `axum` | 0.8.9 | Routage, extracteurs, réponses |
| Runtime async | `tokio` | 1.54.1 (`full`) | Exécution asynchrone, écoute TCP |
| Client HTTP | `reqwest` | 0.13.5 (`json`) | Appel à l'API externe |
| Hachage | `argon2` | 0.6.0 | Hachage et vérification du mot de passe |
| Sérialisation | `serde` / `serde_json` | 1.0.229 / 1.0.154 | Conversion JSON ↔ types Rust |

---

## 3. Résultat

### Routes implémentées

| Méthode | Route | Comportement | Réponse |
|---|---|---|---|
| `GET` | `/health` | Renvoie l'état du serveur | `200` `{"status": "ok"}` |
| `GET` | `/pull` | Appelle `https://jsonplaceholder.typicode.com/todos/1` et renvoie le résultat | `200` `{"result": {...}}` |
| `POST` | `/login` | Hache le mot de passe de référence, puis vérifie celui du body | `200` `{"message": "logged in"}` ou `401` `{"error": "identifiants invalides"}` |

### Reproduire

Lancer le serveur depuis `spikes/backend/rustSpike/spike` :

```bash
cargo run
```

Le serveur écoute sur `http://localhost:3000`.

| Test | Requête | Résultat attendu |
|---|---|---|
| Santé | `GET /health` | `200` |
| API externe | `GET /pull` | `200` avec le contenu de la tâche n° 1 |
| Bon mot de passe | `POST /login`, `Content-Type: application/json`, body `"12345"` | `200` |
| Mauvais mot de passe | `POST /login`, `Content-Type: application/json`, body `"mauvais"` | `401` |
| Body invalide | `POST /login`, body `{"password": "12345"}` | `422` (rejeté automatiquement par Axum) |

---

## 4. Journal

| Étape | Ce qui a été fait | Difficultés |
|---|---|---|
| Installation | Installation de Rust via `rustup`, création du projet avec `cargo new`, ajout des dépendances avec `cargo add` | Aucune |
| Route health | Création du `Router`, premier handler renvoyant du JSON | Erreur d'inférence de type sur le `Router` (voir 5.1) |
| Lancement du serveur | Ajout de `#[tokio::main]`, `TcpListener` et `axum::serve` | Compréhension de `async`/`.await` et de `.unwrap()` |
| Login | Hachage Argon2 du mot de passe de référence, vérification du mot de passe reçu, réponses 200/401 | Erreurs 5.2 à 5.6 |
| API externe | Appel GET avec `reqwest`, décodage de la réponse en `Value` | Erreur 5.7 |
| Tests manuels | Vérification des routes avec Postman | Requête mal construite au premier essai (paramètre dans l'URL au lieu du body) |

---

## 5. Difficultés rencontrées

Toutes les difficultés sont liées à la découverte du langage. Chacune a été résolue en quelques minutes, en s'appuyant sur les messages du compilateur.

| # | Erreur | Cause | Résolution | Ce qu'elle montre |
|---|---|---|---|---|
| 5.1 | `E0283` : *type annotations needed* sur `Router` | Le router était créé sans être utilisé : le compilateur ne pouvait pas déduire le type de son state | Lancer le serveur avec `axum::serve(listener, app)` | Tous les types doivent être connus à la compilation, et le compilateur les déduit de l'usage |
| 5.2 | `E0277` : `?` interdit dans une fonction qui renvoie `Json<Value>` | `?` ne fonctionne que dans une fonction qui renvoie un `Result` | Remplacé par `.unwrap()` ou un `match` | Rust oblige à décider explicitement du traitement de chaque erreur |
| 5.3 | `E0308` : *expected `&[u8]`, found `String`* | Argon2 attend des octets, pas du texte | Conversion avec `.as_bytes()` | Aucune conversion de type implicite, contrairement à JS |
| 5.4 | Bug logique (sans erreur de compilation) | `.to_string()` sur une `Value` renvoie sa représentation JSON, guillemets compris | Utilisation de `.as_str()` | Le compilateur n'attrape pas tout : les erreurs de logique restent possibles |
| 5.5 | Types inconnus (`Deserialize`, `StatusCode`) | Imports manquants | Ajout des `use` (aide de rust-analyzer avec `Ctrl+.`) | Tout doit être importé explicitement ; l'outillage aide beaucoup |
| 5.6 | `422 Unprocessable Entity` : *invalid type: map, expected a string* | Le body envoyé était un objet alors que le handler attendait une chaîne | Envoi d'une chaîne JSON dans le body | Le JSON entrant est validé automatiquement selon le type déclaré, avant d'entrer dans le handler |
| 5.7 | `E0277` : `Serialize` non implémenté pour `Response` et `Error` | `reqwest::get` renvoie un `Result<Response>`, pas les données | Enchaînement `.await.unwrap().json().await.unwrap()`, avec le type `Value` précisé | Chaque étape (envoi, lecture du body) est explicite et peut échouer |

---

## 6. Évaluation

| Critère | Note        | Justification |
|---|-------------|---|
| Rapidité de développement | 5/5         | Les trois objectifs ont été atteints en 1 h 30 sur un time-box de 2 h, sans connaissance préalable du langage. |
| Courbe d'apprentissage | 4/5         | Sept difficultés en 1 h 30, toutes liées à des notions nouvelles (`Result`, traits, types stricts, `async`). Les messages du compilateur sont détaillés et guident vers la correction, mais la prise en main demande un vrai investissement. |
| Documentation et écosystème | 4/5         | Une crate mature existe pour chaque besoin (Axum, reqwest, Argon2, serde), avec des exemples sur docs.rs. Point d'attention : l'API change selon les versions (Argon2 0.6 diffère des tutoriels existants). |
| Sécurité | 4/5         | Typage strict, validation automatique du JSON entrant, Argon2 disponible directement, sûreté mémoire garantie par le langage. La sécurité applicative dépend toujours du développeur. |
| Robustesse et gestion des erreurs | 4/5         | Le langage force à traiter chaque erreur possible. Dans le spike, les erreurs sont traitées par `.unwrap()`, ce qui ferait planter une requête si l'API externe ne répondait pas. |
| Temps de compilation | 2/5         | Non mesuré précisément. La compilation est nettement plus longue qu'avec JavaScript, où il n'y en a pas, surtout la première avec toutes les dépendances. |
| Performance | Non évaluée | Non mesurée dans ce spike. La réputation de Rust sur ce point reste à vérifier par une mesure. |

### Ressenti du développeur
Langage agréable à utiliser, rapide à prendre en main pour les besoins du spike, avec un écosystème riche. Il pousse à écrire du code propre et explicite.

---

## 7. Risques et limites

- **Temps de compilation :** il ralentit la boucle « modification → test » et pourrait allonger le build Docker et la CI.
- **Gestion des erreurs du spike :** les `.unwrap()` sont acceptables pour un prototype, mais une erreur de l'API externe fait actuellement planter la requête au lieu de renvoyer un `502`.
- **Login simplifié :** le hash du mot de passe de référence est recalculé à chaque requête. Dans le produit, il serait stocké en base et seulement vérifié.

---

## 8. Ce qui reste inconnu

- L'accès à une base de données (pistes : `sqlx`, `SeaORM`, `Diesel`).
- Les performances réelles et la consommation mémoire.
- Le temps de build dans Docker.
- La capacité de l'ensemble de l'équipe à maintenir du code Rust.

---

## 9. Recommandation

**Go conditionnel.** Rust/Axum est viable pour le backend d'AREA : les trois objectifs ont été atteints dans le time-box par un développeur débutant en Rust, avec un écosystème qui couvre les besoins du projet et un langage qui impose une gestion rigoureuse des erreurs.

La décision finale sera prise après la comparaison avec le spike Django, mené sur le même périmètre et avec les mêmes critères.

---

## 10. Prochaines étapes

1. Réaliser le spike Django avec le même périmètre, les mêmes critères et le même time-box.
2. Mesurer le temps de compilation et la performance des deux solutions, pour noter ces critères sur des données.
3. Rédiger le document de comparaison back-end et prendre la décision.