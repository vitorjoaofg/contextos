use serde::{Deserialize, Serialize};
use std::path::Path;
use anyhow::{Context, Result};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProjectConfig {
    pub version: u32,
    pub project: ProjectInfo,
    pub ingest: IngestConfig,
    pub retrieval: RetrievalConfig,
    pub providers: ProvidersConfig,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProjectInfo {
    pub id: String,
    pub name: String,
    pub tags: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct IngestConfig {
    pub paths: Vec<String>,
    pub exclude: Vec<String>,
    pub chunking: ChunkingConfig,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ChunkingConfig {
    pub max_chunk_size: usize,
    pub overlap: usize,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct RetrievalConfig {
    pub top_k: usize,
    pub min_score: f32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ProvidersConfig {
    pub embeddings: EmbeddingsProvider,
    pub vector_store: VectorStoreProvider,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EmbeddingsProvider {
    pub provider: String,
    pub model: String,
    pub api_key_env: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct VectorStoreProvider {
    pub provider: String,
    pub url: String,
    pub collection: String,
}

impl ProjectConfig {
    pub fn from_file(path: impl AsRef<Path>) -> Result<Self> {
        let content = std::fs::read_to_string(path.as_ref())
            .context("Failed to read config file")?;
        let config: ProjectConfig = serde_yaml::from_str(&content)
            .context("Failed to parse config YAML")?;
        Ok(config)
    }

    pub fn save(&self, path: impl AsRef<Path>) -> Result<()> {
        let yaml = serde_yaml::to_string(self)
            .context("Failed to serialize config")?;
        std::fs::write(path.as_ref(), yaml)
            .context("Failed to write config file")?;
        Ok(())
    }

    pub fn default_for_project(id: String, name: String) -> Self {
        Self {
            version: 1,
            project: ProjectInfo {
                id: id.clone(),
                name,
                tags: vec![],
            },
            ingest: IngestConfig {
                paths: vec![
                    "src/**/*".into(),
                    "docs/**/*".into(),
                ],
                exclude: vec![
                    "**/node_modules/**".into(),
                    "**/__pycache__/**".into(),
                    "**/target/**".into(),
                    "**/.git/**".into(),
                    "**/.venv/**".into(),
                ],
                chunking: ChunkingConfig {
                    max_chunk_size: 1000,
                    overlap: 100,
                },
            },
            retrieval: RetrievalConfig {
                top_k: 10,
                min_score: 0.7,
            },
            providers: ProvidersConfig {
                embeddings: EmbeddingsProvider {
                    provider: "openai".into(),
                    model: "text-embedding-3-small".into(),
                    api_key_env: "OPENAI_API_KEY".into(),
                },
                vector_store: VectorStoreProvider {
                    provider: "qdrant".into(),
                    url: "http://localhost:6333".into(),
                    collection: id,
                },
            },
        }
    }
}
