use anyhow::{Context, Result};
use async_trait::async_trait;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

#[async_trait]
pub trait EmbeddingsClient: Send + Sync {
    async fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>>;
}

pub struct OpenAIEmbeddings {
    api_key: String,
    model: String,
}

impl OpenAIEmbeddings {
    pub fn new(api_key: String, model: String) -> Self {
        Self { api_key, model }
    }

    pub fn from_env(model: String) -> Result<Self> {
        let api_key = std::env::var("OPENAI_API_KEY")
            .context("OPENAI_API_KEY not set")?;
        Ok(Self::new(api_key, model))
    }

    fn mock_embeddings(&self, texts: Vec<String>) -> Vec<Vec<f32>> {
        texts
            .iter()
            .map(|text| generate_mock_embedding(text))
            .collect()
    }

    fn is_mock_mode() -> bool {
        matches!(
            std::env::var("CONTEXTOS_USE_MOCK_EMBEDDINGS"),
            Ok(val) if val == "1" || val.eq_ignore_ascii_case("true")
        )
    }
}

#[derive(Serialize)]
struct EmbeddingRequest {
    input: Vec<String>,
    model: String,
}

#[derive(Deserialize)]
struct EmbeddingResponse {
    data: Vec<EmbeddingData>,
}

#[derive(Deserialize)]
struct EmbeddingData {
    embedding: Vec<f32>,
}

#[async_trait]
impl EmbeddingsClient for OpenAIEmbeddings {
    async fn embed(&self, texts: Vec<String>) -> Result<Vec<Vec<f32>>> {
        if Self::is_mock_mode() {
            return Ok(self.mock_embeddings(texts));
        }

        let request = EmbeddingRequest {
            input: texts,
            model: self.model.clone(),
        };

        let client = reqwest::Client::new();
        let response = client
            .post("https://api.openai.com/v1/embeddings")
            .header("Authorization", format!("Bearer {}", self.api_key))
            .header("Content-Type", "application/json")
            .json(&request)
            .send()
            .await
            .context("Failed to call OpenAI API")?;

        if !response.status().is_success() {
            let status = response.status();
            let body = response.text().await?;
            anyhow::bail!("OpenAI API error {}: {}", status, body);
        }

        let result: EmbeddingResponse = response.json().await
            .context("Failed to parse OpenAI response")?;

        Ok(result.data.into_iter().map(|d| d.embedding).collect())
    }
}

fn generate_mock_embedding(text: &str) -> Vec<f32> {
    const DIM: usize = 1536;
    let mut hasher = Sha256::new();
    hasher.update(text.as_bytes());
    let digest = hasher.finalize();

    let mut state = 0u64;
    for chunk in digest.as_slice().chunks(8) {
        let mut bytes = [0u8; 8];
        for (idx, b) in chunk.iter().enumerate() {
            bytes[idx] = *b;
        }
        state ^= u64::from_le_bytes(bytes);
    }

    let mut values = Vec::with_capacity(DIM);
    for i in 0..DIM {
        state = state
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407)
            ^ (i as u64);
        let normalized = ((state >> 11) as f64) / ((1u64 << 53) as f64);
        values.push((normalized as f32 * 2.0) - 1.0);
    }

    values
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn mock_embedding_produces_expected_dimension() {
        std::env::set_var("CONTEXTOS_USE_MOCK_EMBEDDINGS", "1");
        let client = OpenAIEmbeddings::new("test".into(), "model".into());
        let result = client.embed(vec!["hello world".to_string()]).await.unwrap();
        assert_eq!(result.len(), 1);
        assert_eq!(result[0].len(), 1536);
    }
}
