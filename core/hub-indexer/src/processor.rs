use anyhow::{Context, Result};
use hub_core::{Chunk, ChunkMetadata, ChunkType, ProjectId};
use sha2::{Sha256, Digest};
use std::path::Path;
use chrono::Utc;
use crate::Chunker;

pub struct FileProcessor {
    chunker: Chunker,
}

impl FileProcessor {
    pub fn new(chunker: Chunker) -> Self {
        Self { chunker }
    }

    pub async fn process_file(
        &self,
        path: &Path,
        project_id: ProjectId,
        tags: Vec<String>,
    ) -> Result<Vec<Chunk>> {
        let content = tokio::fs::read_to_string(path)
            .await
            .context("Failed to read file")?;

        let file_hash = self.hash_content(&content);
        let chunk_type = self.detect_type(path);
        let language = self.detect_language(path);

        let text_chunks = match chunk_type {
            ChunkType::Code => self.chunker.chunk_code(&content, language.as_deref().unwrap_or("text")),
            _ => self.chunker.chunk_text(&content),
        };

        let chunks = text_chunks
            .into_iter()
            .enumerate()
            .map(|(idx, chunk_text)| {
                let metadata = ChunkMetadata {
                    file_path: path.to_string_lossy().to_string(),
                    chunk_type: chunk_type.clone(),
                    language: language.clone(),
                    tags: tags.clone(),
                    created_at: Utc::now().timestamp(),
                    line_start: Some(idx * 50),
                    line_end: Some((idx + 1) * 50),
                    file_hash: file_hash.clone(),
                };

                Chunk::new(project_id.clone(), chunk_text, metadata)
            })
            .collect();

        Ok(chunks)
    }

    fn hash_content(&self, content: &str) -> String {
        let mut hasher = Sha256::new();
        hasher.update(content.as_bytes());
        format!("{:x}", hasher.finalize())
    }

    fn detect_type(&self, path: &Path) -> ChunkType {
        let ext = path.extension().and_then(|e| e.to_str());
        
        match ext {
            Some("rs") | Some("py") | Some("js") | Some("ts") => ChunkType::Code,
            Some("md") | Some("txt") => ChunkType::Doc,
            _ => ChunkType::Doc,
        }
    }

    fn detect_language(&self, path: &Path) -> Option<String> {
        path.extension()
            .and_then(|e| e.to_str())
            .map(|ext| match ext {
                "rs" => "rust",
                "py" => "python",
                "js" => "javascript",
                "ts" => "typescript",
                _ => "text",
            })
            .map(String::from)
    }
}
