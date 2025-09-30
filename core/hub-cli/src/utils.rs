use std::path::PathBuf;
use anyhow::{Context, Result};

pub fn get_project_root() -> Result<PathBuf> {
    std::env::current_dir().context("Failed to get current directory")
}

pub fn slugify(s: &str) -> String {
    s.to_lowercase()
        .chars()
        .map(|c| if c.is_alphanumeric() { c } else { '-' })
        .collect::<String>()
        .split('-')
        .filter(|s| !s.is_empty())
        .collect::<Vec<_>>()
        .join("-")
}

pub fn find_config() -> Result<PathBuf> {
    let root = get_project_root()?;
    let config_path = root.join(".contextos.yaml");
    
    if !config_path.exists() {
        anyhow::bail!("Not a ContextOS project (no .contextos.yaml found)\n\nRun 'contextos init' to initialize");
    }
    
    Ok(config_path)
}
