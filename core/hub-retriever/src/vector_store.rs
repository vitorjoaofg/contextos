use anyhow::{Context, Result};
use async_trait::async_trait;
use hub_core::{Chunk, SearchResult};
use qdrant_client::client::{QdrantClient, QdrantClientConfig};
use qdrant_client::qdrant::Value;
use qdrant_client::qdrant::{
    CreateCollection, Distance, PointId, PointStruct, SearchPoints, VectorParams, VectorsConfig,
};
use qdrant_client::qdrant::vectors_config::Config as VectorsConfigVariant;
use serde_json::Value as JsonValue;
use std::collections::HashMap;
use std::time::Duration;

#[async_trait]
pub trait VectorStore: Send + Sync {
    async fn ensure_collection(&self, collection: &str, vector_size: usize) -> Result<()>;
    async fn upsert_chunks(&self, collection: &str, chunks: Vec<Chunk>) -> Result<()>;
    async fn search(
        &self,
        collection: &str,
        embedding: Vec<f32>,
        top_k: usize,
        score_threshold: f32,
    ) -> Result<Vec<SearchResult>>;
}

pub struct QdrantStore {
    client: QdrantClient,
}

impl QdrantStore {
    pub fn new(url: String) -> Result<Self> {
        let mut config = QdrantClientConfig::from_url(&url);
        config.timeout = Duration::from_secs(5);
        config.connect_timeout = Duration::from_secs(5);
        let client = QdrantClient::new(Some(config))?;
        Ok(Self { client })
    }
}

#[async_trait]
impl VectorStore for QdrantStore {
    async fn ensure_collection(&self, collection: &str, vector_size: usize) -> Result<()> {
        if self.client.collection_exists(collection).await? {
            return Ok(());
        }

        let create = CreateCollection {
            collection_name: collection.to_string(),
            vectors_config: Some(VectorsConfig {
                config: Some(VectorsConfigVariant::Params(VectorParams {
                    size: vector_size as u64,
                    distance: Distance::Cosine as i32,
                    ..Default::default()
                })),
            }),
            ..Default::default()
        };

        self.client.create_collection(&create).await?;

        Ok(())
    }

    async fn upsert_chunks(&self, collection: &str, chunks: Vec<Chunk>) -> Result<()> {
        if chunks.is_empty() {
            return Ok(());
        }

        let points = chunks
            .into_iter()
            .map(|mut chunk| -> Result<PointStruct> {
                let embedding = chunk
                    .embedding
                    .take()
                    .context("Chunk missing embedding")?;

                if embedding.is_empty() {
                    anyhow::bail!("Generated embedding is empty for {}", chunk.metadata.file_path);
                }

                let payload_json = serde_json::to_value(&chunk)?;
                let payload_value: Value = payload_json.into();

                let mut payload = HashMap::new();
                payload.insert("chunk".to_string(), payload_value);

                Ok(PointStruct {
                    id: Some(PointId::from(chunk.id.clone())),
                    vectors: Some(embedding.into()),
                    payload,
                })
            })
            .collect::<Result<Vec<_>>>()?;

        self.client
            .upsert_points(collection, None, points, None)
            .await?;

        Ok(())
    }

    async fn search(
        &self,
        collection: &str,
        embedding: Vec<f32>,
        top_k: usize,
        score_threshold: f32,
    ) -> Result<Vec<SearchResult>> {
        let request = SearchPoints {
            collection_name: collection.to_string(),
            vector: embedding,
            limit: top_k as u64,
            with_payload: Some(true.into()),
            score_threshold: if score_threshold > 0.0 {
                Some(score_threshold)
            } else {
                None
            },
            ..Default::default()
        };

        let response = self.client.search_points(&request).await?;

        let mut results = Vec::new();
        for point in response.result {
            if let Some(payload_value) = point.payload.get("chunk") {
                let chunk_json: JsonValue = payload_value.clone().into();
                let chunk: Chunk = serde_json::from_value(chunk_json)?;
                results.push(SearchResult {
                    chunk,
                    score: point.score,
                });
            }
        }

        Ok(results)
    }
}
