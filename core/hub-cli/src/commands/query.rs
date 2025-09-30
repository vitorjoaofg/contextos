use anyhow::{Context, Result};
use console::style;
use hub_core::ProjectConfig;
use hub_retriever::{EmbeddingsClient, OpenAIEmbeddings, QdrantStore, VectorStore};
use crate::utils::find_config;

pub async fn run(query: String, top_k: usize) -> Result<()> {
    println!("{}", style("🔎 Querying context...").cyan().bold());
    println!("   {} {}", style("Query:").dim(), &query);
    println!();

    let config_path = find_config()?;
    let config = ProjectConfig::from_file(&config_path)?;

    let api_key = std::env::var(&config.providers.embeddings.api_key_env)
        .with_context(|| format!(
            "{} not set",
            config.providers.embeddings.api_key_env
        ))?;

    let embeddings_client = OpenAIEmbeddings::new(api_key, config.providers.embeddings.model.clone());
    let embedding = embeddings_client
        .embed(vec![query.clone()])
        .await?
        .into_iter()
        .next()
        .context("Failed to generate embedding for query")?;

    let vector_store = QdrantStore::new(config.providers.vector_store.url.clone())?;
    let results = vector_store
        .search(
            &config.providers.vector_store.collection,
            embedding,
            top_k,
            config.retrieval.min_score,
        )
        .await?;

    if results.is_empty() {
        println!("   {} No matching context found", style("!" ).yellow());
        return Ok(());
    }

    println!("{}", style("Results").cyan().bold());

    for (idx, result) in results.iter().enumerate() {
        let chunk = &result.chunk;
        println!("{} {}  score {:.3}", style(format!("{:>2}.", idx + 1)).green(), chunk.metadata.file_path, result.score);
        if let Some(language) = &chunk.metadata.language {
            println!("      {} {}", style("Language:").dim(), language);
        }
        if let Some(start) = chunk.metadata.line_start {
            if let Some(end) = chunk.metadata.line_end {
                println!("      {} {}-{}", style("Lines:").dim(), start, end);
            }
        }
        let preview = chunk
            .content
            .lines()
            .take(6)
            .collect::<Vec<_>>()
            .join("\n");
        println!("      {}", style("---").dim());
        println!("{}", preview);
        println!("      {}", style("---").dim());
        println!();
    }

    Ok(())
}
