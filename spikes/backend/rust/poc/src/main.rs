use argon2::{
    Argon2,
    password_hash::{PasswordHasher, PasswordVerifier, phc::PasswordHash},
};
use axum::http::StatusCode;
use axum::{Json, Router, routing::get, routing::post};
use serde_json::{Value, json};

async fn pull_api() -> Json<Value> {
    let fetch_result: Value = reqwest::get("https://jsonplaceholder.typicode.com/todos/1")
        .await
        .unwrap()
        .json()
        .await
        .unwrap();

    Json(json!({"result": fetch_result}))
}
async fn login(Json(body): Json<String>) -> (StatusCode, Json<Value>) {
    let user = json!({"password" : "12345"});
    let argon2 = Argon2::default();
    let hash = argon2
        .hash_password(user["password"].as_str().unwrap().as_bytes())
        .unwrap()
        .to_string();
    let parsed_hash = PasswordHash::new(&hash).unwrap();

    match Argon2::default().verify_password(body.as_bytes(), &parsed_hash) {
        Ok(()) => (StatusCode::OK, Json(json!({ "message": "logged in" }))),
        Err(_) => (
            StatusCode::UNAUTHORIZED,
            Json(json!({ "error": "invalid credentials" })),
        ),
    }
}

async fn health() -> Json<Value> {
    Json(json!({ "status": "ok" }))
}

#[tokio::main]
async fn main() {
    let app = Router::new()
        .route("/health", get(health))
        .route("/login", post(login))
        .route("/pull", get(pull_api));

    let listener = tokio::net::TcpListener::bind("0.0.0.0:3000").await.unwrap();
    println!("Server running on http://localhost:3000");
    axum::serve(listener, app).await.unwrap();
}
