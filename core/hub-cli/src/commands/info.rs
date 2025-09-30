use anyhow::Result;
use console::style;
use hub_core::ProjectConfig;
use crate::utils::find_config;

pub async fn run() -> Result<()> {
    let config_path = find_config()?;
    let config = ProjectConfig::from_file(&config_path)?;
    
    println!("{}", style("📊 Project Information").cyan().bold());
    println!();
    println!("   {} {}", style("Name:").dim(), config.project.name);
    println!("   {} {}", style("ID:").dim(), config.project.id);
    
    if !config.project.tags.is_empty() {
        println!("   {} {:?}", style("Tags:").dim(), config.project.tags);
    }
    
    println!();
    println!("{}", style("Providers").cyan());
    println!("   {} {} ({})", 
        style("Embeddings:").dim(),
        config.providers.embeddings.provider,
        config.providers.embeddings.model
    );
    println!("   {} {} ({})",
        style("Vector Store:").dim(),
        config.providers.vector_store.provider,
        config.providers.vector_store.url
    );
    
    println!();
    println!("{}", style("Retrieval").cyan());
    println!("   {} {}", style("Top K:").dim(), config.retrieval.top_k);
    println!("   {} {}", style("Min Score:").dim(), config.retrieval.min_score);
    
    Ok(())
}
