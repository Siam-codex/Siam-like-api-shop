// =====================================================================
//  SIAM CODEX  •  FF LIKE API WEB BACKEND (Axum)
//  Credit : SIAM CODEX   |   TG : https://t.me/SIAM_CODEXX
// =====================================================================
use axum::{
    extract::State,
    http::StatusCode,
    response::{Html, IntoResponse, Response},
    routing::{get, post},
    Json, Router,
};
use serde::Deserialize;
use serde_json::{json, Value};
use std::{net::SocketAddr, sync::Arc, time::Duration};
use tower_http::{cors::CorsLayer, services::ServeDir};
use tracing::{error, info};
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt, EnvFilter};

#[derive(Clone)]
struct AppState {
    api_url: String,
    http: reqwest::Client,
}

#[derive(Deserialize)]
struct LoginReq {
    key: String,
}

#[derive(Deserialize)]
struct SendLikeReq {
    key: String,
    uid: String,
}

#[derive(Deserialize)]
struct KeyQuery {
    key: Option<String>,
}

// ---------------------------------------------------------------------
// HTTP helpers
// ---------------------------------------------------------------------
impl AppState {
    async fn get_api(&self, path: &str, params: &[(&str, &str)]) -> Result<(u16, Value), String> {
        let url = format!("{}{}", self.api_url.trim_end_matches('/'), path);
        let resp = self
            .http
            .get(&url)
            .query(params)
            .send()
            .await
            .map_err(|e| e.to_string())?;
        let status = resp.status().as_u16();
        let body: Value = resp.json().await.map_err(|e| e.to_string())?;
        Ok((status, body))
    }
}

fn status_from_u16(code: u16) -> StatusCode {
    StatusCode::from_u16(code).unwrap_or(StatusCode::BAD_GATEWAY)
}

// ---------------------------------------------------------------------
// Static pages
// ---------------------------------------------------------------------
async fn landing_page() -> Html<&'static str> {
    Html(include_str!("../static/index.html"))
}

async fn dashboard_page() -> Html<&'static str> {
    Html(include_str!("../static/dashboard.html"))
}

// ---------------------------------------------------------------------
// API handlers
// ---------------------------------------------------------------------
async fn api_health(State(st): State<AppState>) -> Response {
    match st.get_api("/health", &[]).await {
        Ok((_, body)) => (StatusCode::OK, Json(body)).into_response(),
        Err(e) => (
            StatusCode::BAD_GATEWAY,
            Json(json!({ "status": "down", "error": e })),
        )
            .into_response(),
    }
}

async fn api_login(State(st): State<AppState>, Json(body): Json<LoginReq>) -> Response {
    let key = body.key.trim().to_string();
    if key.is_empty() {
        return (
            StatusCode::BAD_REQUEST,
            Json(json!({ "error": "Key required" })),
        )
            .into_response();
    }

    match st.get_api("/check", &[("key", &key)]).await {
        Ok((status, val)) => {
            if status >= 400 {
                return (status_from_u16(status), Json(val)).into_response();
            }
            let expired = val.get("expired").and_then(|v| v.as_bool()).unwrap_or(false);
            if expired {
                return (
                    StatusCode::FORBIDDEN,
                    Json(json!({
                        "error": "Key Expired",
                        "expiry_date": val.get("expiry_date"),
                    })),
                )
                    .into_response();
            }
            (StatusCode::OK, Json(val)).into_response()
        }
        Err(e) => {
            error!("login api error: {e}");
            (
                StatusCode::BAD_GATEWAY,
                Json(json!({ "error": format!("API error: {e}") })),
            )
                .into_response()
        }
    }
}

async fn api_info(State(st): State<AppState>, q: axum::extract::Query<KeyQuery>) -> Response {
    let key = match q.key.as_deref().map(str::trim).filter(|s| !s.is_empty()) {
        Some(k) => k.to_string(),
        None => {
            return (
                StatusCode::BAD_REQUEST,
                Json(json!({ "error": "key is required" })),
            )
                .into_response()
        }
    };
    match st.get_api("/check", &[("key", &key)]).await {
        Ok((status, body)) => (status_from_u16(status), Json(body)).into_response(),
        Err(e) => (
            StatusCode::BAD_GATEWAY,
            Json(json!({ "error": format!("API error: {e}") })),
        )
            .into_response(),
    }
}

async fn api_send_like(State(st): State<AppState>, Json(body): Json<SendLikeReq>) -> Response {
    let key = body.key.trim().to_string();
    let uid = body.uid.trim().to_string();

    if key.is_empty() {
        return (
            StatusCode::BAD_REQUEST,
            Json(json!({ "error": "key is required" })),
        )
            .into_response();
    }
    if !uid.chars().all(|c| c.is_ascii_digit()) || uid.len() < 6 || uid.len() > 12 {
        return (
            StatusCode::BAD_REQUEST,
            Json(json!({ "error": "Invalid UID (must be 6–12 digits)" })),
        )
            .into_response();
    }

    match st.get_api("/like", &[("key", &key), ("uid", &uid)]).await {
        Ok((status, body)) => (status_from_u16(status), Json(body)).into_response(),
        Err(e) => (
            StatusCode::BAD_GATEWAY,
            Json(json!({ "error": format!("API error: {e}") })),
        )
            .into_response(),
    }
}

async fn api_history(State(st): State<AppState>, q: axum::extract::Query<KeyQuery>) -> Response {
    let key = match q.key.as_deref().map(str::trim).filter(|s| !s.is_empty()) {
        Some(k) => k.to_string(),
        None => {
            return (
                StatusCode::BAD_REQUEST,
                Json(json!({ "error": "key is required" })),
            )
                .into_response()
        }
    };
    match st.get_api("/history", &[("key", &key)]).await {
        Ok((status, body)) => (status_from_u16(status), Json(body)).into_response(),
        Err(e) => (
            StatusCode::BAD_GATEWAY,
            Json(json!({ "error": format!("API error: {e}") })),
        )
            .into_response(),
    }
}

// ---------------------------------------------------------------------
// main
// ---------------------------------------------------------------------
#[tokio::main]
async fn main() {
    dotenvy::dotenv().ok();

    tracing_subscriber::registry()
        .with(EnvFilter::try_from_default_env().unwrap_or_else(|_| "info,tower_http=info".into()))
        .with(tracing_subscriber::fmt::layer())
        .init();

    let api_url = std::env::var("API_URL")
        .unwrap_or_else(|_| "http://localhost:5000".to_string());
    let port: u16 = std::env::var("PORT")
        .ok()
        .and_then(|p| p.parse().ok())
        .unwrap_or(8080);

    let http = reqwest::Client::builder()
        .timeout(Duration::from_secs(120))
        .user_agent("SIAM-CODEX-Web/1.0")
        .build()
        .expect("reqwest client");

    let state = AppState {
        api_url,
        http,
    };

    let app = Router::new()
        .route("/", get(landing_page))
        .route("/dashboard", get(dashboard_page))
        .route("/api/health", get(api_health))
        .route("/api/login", post(api_login))
        .route("/api/info", get(api_info))
        .route("/api/send-like", post(api_send_like))
        .route("/api/history", get(api_history))
        .nest_service("/static", ServeDir::new("static"))
        .layer(CorsLayer::permissive())
        .with_state(state);

    let addr = SocketAddr::from(([0, 0, 0, 0], port));
    let listener = tokio::net::TcpListener::bind(addr)
        .await
        .expect("bind");
    info!("SIAM CODEX web backend listening on http://{addr}");
    axum::serve(listener, app).await.unwrap();
}