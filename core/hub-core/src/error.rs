use thiserror::Error;

#[derive(Error, Debug)]
pub enum HubError {
    #[error("Project not found: {0}")]
    ProjectNotFound(String),
    
    #[error("Config error: {0}")]
    ConfigError(String),
    
    #[error("Indexing error: {0}")]
    IndexingError(String),
    
    #[error("Vector store error: {0}")]
    VectorStoreError(String),
    
    #[error("Embeddings error: {0}")]
    EmbeddingsError(String),
    
    #[error("File not found: {0}")]
    FileNotFound(String),
    
    #[error("IO error: {0}")]
    IoError(#[from] std::io::Error),
    
    #[error("{0}")]
    Other(String),
}

pub type Result<T> = std::result::Result<T, HubError>;
