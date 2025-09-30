use anyhow::{Context, Result};
use console::style;
use hub_core::ProjectConfig;
use crate::utils::{get_project_root, slugify};

pub async fn run(name: Option<String>, id: Option<String>) -> Result<()> {
    println!("{}", style("🚀 Initializing ContextOS...").cyan().bold());
    println!();
    
    let root = get_project_root()?;
    
    let config_path = root.join(".contextos.yaml");
    if config_path.exists() {
        anyhow::bail!("ContextOS already initialized in this directory");
    }
    
    let dir_name = root
        .file_name()
        .and_then(|n| n.to_str())
        .unwrap_or("project");
    
    let project_id = id.unwrap_or_else(|| slugify(dir_name));
    let project_name = name.unwrap_or_else(|| dir_name.to_string());
    
    println!("   {} {}", style("Project:").dim(), style(&project_name).green());
    println!("   {} {}", style("ID:").dim(), style(&project_id).green());
    println!();
    
    let config = ProjectConfig::default_for_project(project_id, project_name);
    
    config.save(&config_path)
        .context("Failed to save config")?;
    
    println!("   {} Created .contextos.yaml", style("✓").green());
    
    let hub_dir = root.join(".contextos");
    std::fs::create_dir_all(&hub_dir)
        .context("Failed to create .contextos directory")?;
    
    println!("   {} Created .contextos/ directory", style("✓").green());
    
    println!();
    println!("{}", style("✨ ContextOS initialized successfully!").green().bold());
    println!();
    println!("Next steps:");
    println!("  {} Index your files:  {}", style("1.").cyan(), style("contextos ingest ./src ./docs").yellow());
    println!("  {} Query context:     {}", style("2.").cyan(), style("contextos query \"how does auth work?\"").yellow());
    println!("  {} Start MCP server:  {}", style("3.").cyan(), style("contextos serve").yellow());
    println!();
    
    Ok(())
}
