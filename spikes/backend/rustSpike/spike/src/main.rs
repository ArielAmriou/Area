use axum::{routing::get, routing::post, Json, Router};
use serde_json::{json, Value};


async fn login() -> Json<Value>
{
    Json(json!({"ouais la team": "ouais"}))
}
async fn health() -> Json<Value>
{
    Json(json!({ "status": "ok" }))
}

#[tokio::main]
async fn main() {
    let app = Router::new()
            .route("/health", get(health))
            .route("/login", post(login));
    let listener = tokio::net::TcpListener::bind("0.0.0.0:3000").await.unwrap();
    println!("Serveur lancé sur http://localhost:3000");
    axum::serve(listener, app).await.unwrap();
}
