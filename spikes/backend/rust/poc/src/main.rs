use axum::{routing::get, routing::post, Json, Router};
use axum::http::StatusCode;
use serde_json::{json, Value};
use argon2::{
    password_hash::{PasswordHasher, PasswordVerifier, phc::PasswordHash},
    Argon2
};

async fn pull_api() -> Json<Value>
{
    let fetch_result: Value = reqwest::get("https://jsonplaceholder.typicode.com/todos/1").await.unwrap().json().await.unwrap();

    Json(json!({"result": fetch_result}))
}
async fn login(Json(body): Json<String>) -> (StatusCode, Json<Value>)
{
    let user = json!({"password" : "12345"});
    let argon2 = Argon2::default();
    let hash = argon2.hash_password(user["password"].as_str().unwrap().as_bytes()).unwrap().to_string(); // EN gros c ça qu'on garde en mémoire, ya la fct de hash dedans
    let parsed_hash = PasswordHash::new(&hash).unwrap();

    match Argon2::default().verify_password(body.as_bytes(), &parsed_hash) {
        Ok(()) => (StatusCode::OK, Json(json!({ "message": "logged in" }))),
        Err(_) => (StatusCode::UNAUTHORIZED, Json(json!({ "error": "identifiants invalides" }))),
    }
}

async fn health() -> Json<Value>
{
    Json(json!({ "status": "ok" }))
}

#[tokio::main]
async fn main() {
    let app = Router::new()
            .route("/health", get(health))
            .route("/login", post(login))
            .route("/pull", get(pull_api));

    let listener = tokio::net::TcpListener::bind("0.0.0.0:3000").await.unwrap();
    println!("Serveur lancé sur http://localhost:3000");
    axum::serve(listener, app).await.unwrap();
}
