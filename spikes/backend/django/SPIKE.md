# [Spike] Backend Django - viabilité pour AREA

| | |
|---|---|
| **Auteur** | Leroy Antoine |
| **Date** | 29 novembre 2026 |
| **Code** | `spikes/backend/djangoSpike` |
| **Time-box** | 2 h : **réalisé en 1 h 15 environ** |
| **Statut** | Terminé |
| **Recommandation** | Go conditionnel (décision finale dans le document de comparaison back-end) |

---

## 1. Cadrage

### Question
Django permet-il de développer rapidement et proprement le serveur d'application d'AREA ?

### Contexte
Ce spike alimente le document de choix technologique back-end (Milestone 1 - Plan). Il est comparé au spike Rust (Axum), réalisé avec **le même périmètre, les mêmes critères et le même time-box**.

Point de départ : aucune expérience préalable de Django. Expérience back-end limitée à JavaScript (Express), puis au spike Rust réalisé juste avant.

### Périmètre
Trois objectifs, sans base de données :
1. une route de santé ;
2. un appel à une API externe ;
3. une route de login avec hachage du mot de passe.

Le projet utilise Django seul, sans surcouche dédiée aux API (Django REST Framework ou Django Ninja), pour rester au plus près du périmètre du spike Rust.

### Critères d'acceptation
- [x] `GET /health` renvoie `200` et `{"status": "ok"}`
- [x] `GET /fetch` appelle une API externe et renvoie son résultat dans un JSON
- [x] `POST /login` vérifie un mot de passe haché : `200` si correct, `401` sinon

> **Écarts avec le spike Rust :**
> - L'API externe appelée est `https://api.github.com/events`, et non JSONPlaceholder. L'objectif (appeler une API et renvoyer son résultat) reste le même.
> - Le hachage utilise **PBKDF2**, l'algorithme par défaut de Django, et non Argon2 comme dans le spike Rust. Argon2 est disponible dans Django (paquet `argon2-cffi` et réglage `PASSWORD_HASHERS`), mais n'a pas été configuré.

---

## 2. Stack testée

| Composant | Paquet | Version | Rôle |
|---|---|---|---|
| Langage | Python | 3.12 | - |
| Framework web | `django` | 6.1.3 | Routage, vues, réponses JSON, hachage des mots de passe |
| Client HTTP | `requests` | - | Appel à l'API externe |
| Décodage JSON | `json` (bibliothèque standard) | - | Lecture du body de la requête |

---

## 3. Résultat

### Structure du projet

| Fichier | Rôle |
|---|---|
| `manage.py` | Point d'entrée en ligne de commande (généré, non modifié) |
| `config/settings.py` | Configuration du projet |
| `config/urls.py` | Routes principales, qui incluent celles de l'app `api` |
| `api/urls.py` | Routes de l'app |
| `api/views.py` | Vues (handlers) des trois routes |

### Routes implémentées

| Méthode | Route | Comportement | Réponse |
|---|---|---|---|
| `GET` | `/health` | Renvoie l'état du serveur | `200` `{"status": "ok"}` |
| `GET` | `/fetch` | Appelle `https://api.github.com/events` et renvoie le résultat | `200` `{"response": [...]}` |
| `POST` | `/login` | Hache le mot de passe de référence, puis vérifie celui du body | `200` `{"status": "logged in"}` ou `401` `{"status": "wrong password"}` |

### Reproduire

Depuis `spikes/backend/djangoSpike`, avec l'environnement virtuel activé :

```bash
pip install -r requirements.txt
python manage.py runserver
```

Le serveur écoute sur `http://localhost:8000`. L'avertissement sur les migrations non appliquées peut être ignoré : le spike n'utilise pas de base de données.

| Test | Requête | Résultat attendu |
|---|---|---|
| Santé | `GET /health` | `200` |
| API externe | `GET /fetch` | `200` avec la liste des événements GitHub |
| Bon mot de passe | `POST /login`, `Content-Type: application/json`, body `"12345"` | `200` |
| Mauvais mot de passe | `POST /login`, `Content-Type: application/json`, body `"mauvais"` | `401` |

---

## 4. Journal

| Étape | Ce qui a été fait | Difficultés |
|---|---|---|
| Installation | Création d'un environnement virtuel, installation de Django avec `pip` | Aucune |
| Création du projet | `django-admin startproject`, puis `startapp api` | Compréhension de la structure projet / app / `manage.py` (voir 5.1) |
| Routes | Déclaration des routes dans `config/urls.py` et `api/urls.py` | Aucune |
| Route health | Vue renvoyant un `JsonResponse` | Aucune |
| Login | Hachage avec `make_password`, vérification avec `check_password` | Difficultés 5.2 à 5.7 |
| API externe | Appel GET avec `requests`, renvoi du résultat | Aucune |
| Tests manuels | Vérification des routes avec Postman | Aucune |

---

## 5. Difficultés rencontrées

| # | Difficulté | Cause | Résolution | Ce qu'elle montre |
|---|---|---|---|---|
| 5.1 | Où écrire le code ? | Django génère une structure imposée (projet, apps, `manage.py`, `views.py`, `urls.py`) sans fichier principal à écrire soi-même | Vues dans `api/views.py`, routes dans les `urls.py` | Structure déroutante au départ, mais identique d'un projet Django à l'autre |
| 5.2 | Documentation de l'authentification difficile à exploiter | La page sur l'authentification décrit le système complet (modèle `User`, sessions), qui nécessite une base de données | Utilisation de la page sur la gestion des mots de passe (`make_password`, `check_password`) | Documentation très complète mais dense, difficile à parcourir pour un débutant |
| 5.3 | `403 Forbidden` : *CSRF verification failed* | La protection CSRF, active par défaut, bloque les POST qui ne viennent pas d'un formulaire HTML | Décorateur `@csrf_exempt` sur la vue de login | Sécurité activée par défaut, pensée pour un site web plutôt qu'une API |
| 5.4 | Le login échoue toujours | L'objet `request` entier était passé à `make_password`, au lieu du mot de passe | Lecture du mot de passe dans le body de la requête | `request` contient toute la requête, il faut y extraire les données soi-même |
| 5.5 | Le login échoue toujours | Le mot de passe reçu était haché avant d'être passé à `check_password`, qui attend le mot de passe en clair | Passage du mot de passe en clair à `check_password` | Même piège de compréhension du hachage salé qu'en Rust |
| 5.6 | Le login échoue toujours | `str(request.body)` renvoie la représentation Python des octets (`b'"12345"'`), pas leur contenu | Décodage avec `json.loads(request.body)` | Aucune erreur signalée : le bug n'apparaît qu'à l'exécution |
| 5.7 | Un mauvais mot de passe renvoie `200` | Le statut n'était pas précisé dans la réponse d'échec | Ajout de `status=401` | Le statut par défaut est 200 et rien ne signale l'oubli |

---

## 6. Évaluation

| Critère | Note | Justification |
|---|---|---|
| Rapidité de développement | 5/5 | Les trois objectifs ont été atteints en 1 h 15 environ sur un time-box de 2 h, sans connaissance préalable de Django. |
| Courbe d'apprentissage | 3/5 | Sept difficultés, liées surtout à la structure imposée du framework et à la logique du login. La syntaxe Python est accessible, mais les erreurs de logique ne sont détectées qu'à l'exécution. |
| Documentation et écosystème | 3/5 | Écosystème très riche : hachage, authentification et protection CSRF sont intégrés au framework. Documentation complète mais dense, difficile à exploiter rapidement pour un débutant. |
| Sécurité | 4/5 | Hachage des mots de passe intégré, protection CSRF active par défaut, système d'authentification complet disponible. En revanche, le body de la requête n'est pas validé automatiquement. |
| Robustesse et gestion des erreurs | 2/5 | Rien n'oblige à traiter les erreurs : un JSON invalide ou une API externe indisponible provoquent une erreur 500. Les annotations de type sont optionnelles et ne sont pas vérifiées à l'exécution. |
| Temps de compilation | 5/5 | Aucune compilation. Le serveur se recharge automatiquement à chaque modification. |
| Performance | Non évaluée | Non mesurée dans ce spike. |

---

## 7. Risques et limites

- **Gestion des erreurs absente du spike :** un body qui n'est pas du JSON valide, ou une API externe indisponible, provoquent une erreur 500.
- **Pas de timeout sur l'appel externe :** `requests` n'en applique aucun par défaut. Si l'API ne répond pas, la requête attend indéfiniment.
- **Protection CSRF désactivée** sur la vue de login. Acceptable pour une API utilisant des tokens, mais à traiter explicitement dans le projet.
- **Validation du body manuelle :** le type du body n'est pas vérifié. Un objet JSON à la place d'une chaîne n'est pas rejeté proprement.
- **Login simplifié :** le hash du mot de passe de référence est recalculé à chaque requête, comme dans le spike Rust.
- **Configuration de développement :** la `SECRET_KEY` est écrite en clair dans `settings.py` et `DEBUG` est activé. Les deux devront être gérés par variables d'environnement dans le projet.

---

## 8. Ce qui reste inconnu

- Le choix d'une surcouche pour l'API : Django REST Framework ou Django Ninja.
- L'utilisation du système d'authentification intégré (modèle `User`, `authenticate()`) avec des tokens plutôt que des sessions, nécessaires pour le client mobile.
- La capacité à exécuter des tâches en arrière-plan pour les hooks (Celery, tâches asynchrones).
- Les performances réelles et la consommation mémoire.
- Le temps de build dans Docker.

---

## 9. Recommandation

**Go conditionnel.** Django est viable pour le backend d'AREA : les trois objectifs ont été atteints plus rapidement qu'avec Rust, sans compilation, et le framework intègre de nombreuses briques utiles au projet (hachage, authentification, protection CSRF). En contrepartie, il impose une structure à apprendre et laisse au développeur la responsabilité de la gestion des erreurs et de la validation des entrées.

La décision finale sera prise dans le document de comparaison back-end, à partir de ce spike et du spike Rust.

---

## 10. Prochaines étapes

1. Rédiger le document de comparaison back-end à partir des deux spikes.
2. Mesurer la performance des deux solutions, pour noter ce critère sur des données.
3. Si Django est retenu, évaluer Django REST Framework et Django Ninja.