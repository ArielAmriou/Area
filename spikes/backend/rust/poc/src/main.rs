use argon2::{
    Argon2,
    password_hash::{PasswordHasher, PasswordVerifier, phc::PasswordHash},
};
use axum::http::{HeaderMap, StatusCode};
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
fn users() -> Value {
    json!({
        "antoine": "12345",
        "daniel": "oui",
        "jeanpierre": "test"
    })
}

async fn login(Json(body): Json<Value>) -> (StatusCode, Json<Value>) {
    let invalid = (
        StatusCode::UNAUTHORIZED,
        Json(json!({ "error": "invalid credentials" })),
    );
    let username = body["username"].as_str().unwrap_or("");
    let password = body["password"].as_str().unwrap_or("");
    let users = users();
    let Some(expected) = users[username].as_str() else {
        return invalid;
    };
    let argon2 = Argon2::default();
    let hash = argon2
        .hash_password(expected.as_bytes())
        .unwrap()
        .to_string();
    let parsed_hash = PasswordHash::new(&hash).unwrap();

    match argon2.verify_password(password.as_bytes(), &parsed_hash) {
        Ok(()) => (
            StatusCode::OK,
            Json(json!({ "access_token": username, "token_type": "bearer" })),
        ),
        Err(_) => invalid,
    }
}

async fn me(headers: HeaderMap) -> (StatusCode, Json<Value>) {
    let token = headers
        .get("authorization")
        .and_then(|value| value.to_str().ok())
        .and_then(|value| value.strip_prefix("Bearer "));

    match token {
        Some(username) if users()[username].is_string() => {
            (StatusCode::OK, Json(json!({ "username": username })))
        }
        _ => (
            StatusCode::UNAUTHORIZED,
            Json(json!({ "error": "invalid token" })),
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
        .route("/me", get(me))
        .route("/pull", get(pull_api));

    let listener = tokio::net::TcpListener::bind("0.0.0.0:3000").await.unwrap();
    println!("Server running on http://localhost:3000");
    axum::serve(listener, app).await.unwrap();
}
