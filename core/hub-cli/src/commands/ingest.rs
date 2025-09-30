use anyhow::{Context, Result};
use console::style;
use hub_core::{ProjectConfig, ProjectId};
use hub_indexer::{Chunker, FileProcessor, FileWalker};
use hub_retriever::{EmbeddingsClient, OpenAIEmbeddings, QdrantStore, VectorStore};
use indicatif::{ProgressBar, ProgressStyle};
use crate::utils::find_config;

const EMBEDDING_BATCH_SIZE: usize = 32;

pub async fn run(paths: Vec<String>, tags: Vec<String>) -> Result<()> {
    println!("{}", style("📥 Ingesting files...").cyan().bold());
    println!();

    let config_path = find_config()?;
    let config = ProjectConfig::from_file(&config_path)?;

    let ingest_paths = if paths.is_empty() {
        config.ingest.paths.clone()
    } else {
        paths
    };

    println!("   {} Scanning files...", style("→").cyan());

    let walker = FileWalker::new(".")
        .with_patterns(ingest_paths)
        .with_exclude(config.ingest.exclude.clone());

    let files = walker.walk().context("Failed to walk files")?;

    println!("   {} Found {} files", style("✓").green(), files.len());
    println!();

    if files.is_empty() {
        println!("   {} No files to ingest", style("!").yellow());
        return Ok(());
    }

    let chunker = Chunker::new(
        config.ingest.chunking.max_chunk_size,
        config.ingest.chunking.overlap,
    );
    let processor = FileProcessor::new(chunker);

    let pb = ProgressBar::new(files.len() as u64);
    pb.set_style(
        ProgressStyle::default_bar()
            .template("   {bar:40.cyan/blue} {pos}/{len} {msg}")
            .unwrap()
            .progress_chars("█▓▒░ "),
    );

    let mut all_chunks = Vec::new();

    for file in &files {
        let mut chunks = processor
            .process_file(
                file,
                ProjectId::new(config.project.id.clone()),
                tags.clone(),
            )
            .await?;

        all_chunks.append(&mut chunks);

        pb.inc(1);
        pb.set_message(file.display().to_string());
    }

    pb.finish_with_message("Files processed");
    println!();

    if all_chunks.is_empty() {
        println!("   {} No content chunks generated", style("!").yellow());
        return Ok(());
    }

    println!("   {} Generating embeddings ({} chunks)...", style("→").cyan(), all_chunks.len());

    let api_key = std::env::var(&config.providers.embeddings.api_key_env)
        .with_context(|| format!(
            "{} not set",
            config.providers.embeddings.api_key_env
        ))?;

    let embeddings_client = OpenAIEmbeddings::new(api_key, config.providers.embeddings.model.clone());
    let mut embeddings = Vec::with_capacity(all_chunks.len());
    let batches = (all_chunks.len() + EMBEDDING_BATCH_SIZE - 1) / EMBEDDING_BATCH_SIZE;
    let epb = ProgressBar::new(batches as u64);
    epb.set_style(
        ProgressStyle::default_bar()
            .template("   {bar:40.magenta/blue} {pos}/{len} Embedding batch")
            .unwrap()
            .progress_chars("█▓▒░ "),
    );

    for batch in all_chunks.chunks(EMBEDDING_BATCH_SIZE) {
        let texts = batch.iter().map(|chunk| chunk.content.clone()).collect();
        let batch_embeddings = embeddings_client.embed(texts).await?;
        embeddings.extend(batch_embeddings);
        epb.inc(1);
    }

    epb.finish_with_message("Embeddings ready");

    let chunk_count = embeddings.len();
    if chunk_count != all_chunks.len() {
        anyhow::bail!("Embedding count mismatch: expected {} got {}", all_chunks.len(), chunk_count);
    }

    let vector_size = embeddings.first().map(|v| v.len()).unwrap_or_default();

    for (chunk, embedding) in all_chunks.iter_mut().zip(embeddings.into_iter()) {
        chunk.embedding = Some(embedding);
    }

    println!("   {} Connecting to Qdrant...", style("→").cyan());
    let vector_store = QdrantStore::new(config.providers.vector_store.url.clone())?;

    vector_store
        .ensure_collection(&config.providers.vector_store.collection, vector_size)
        .await?;

    println!("   {} Uploading chunks to vector store...", style("→").cyan());
    vector_store
        .upsert_chunks(&config.providers.vector_store.collection, all_chunks)
        .await?;

    println!();
    println!("{}", style("✨ Ingestion complete!").green().bold());
    println!();
    println!("   {} {} files processed", style("Files:").dim(), files.len());
    println!("   {} {} chunks indexed", style("Chunks:").dim(), chunk_count);
    println!();
    println!("{}:", style("Note").yellow());
    println!("   Vector store: {}", config.providers.vector_store.url);

    Ok(())
}
