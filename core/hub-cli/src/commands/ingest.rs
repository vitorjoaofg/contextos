use anyhow::{Context, Result};
use console::style;
use hub_core::ProjectConfig;
use hub_indexer::{FileWalker, Chunker, FileProcessor};
use indicatif::{ProgressBar, ProgressStyle};
use crate::utils::find_config;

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

    let files = walker.walk()
        .context("Failed to walk files")?;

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

    let mut total_chunks = 0;

    for file in &files {
        let chunks = processor
            .process_file(
                file,
                hub_core::ProjectId::new(config.project.id.clone()),
                tags.clone(),
            )
            .await?;

        total_chunks += chunks.len();
        
        pb.inc(1);
        pb.set_message(file.display().to_string());
    }

    pb.finish_with_message("Done");
    println!();
    println!("{}", style("✨ Ingestion complete!").green().bold());
    println!();
    println!("   {} {} files processed", style("Files:").dim(), files.len());
    println!("   {} {} chunks created", style("Chunks:").dim(), total_chunks);
    println!();
    println!("{}:", style("Note").yellow());
    println!("   Embeddings will be added in Phase 3");

    Ok(())
}
