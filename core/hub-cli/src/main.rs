use clap::{Parser, Subcommand};
use anyhow::Result;

mod commands;
mod utils;

#[derive(Parser)]
#[command(name = "contextos")]
#[command(about = "ContextOS - The missing context layer for AI development")]
#[command(version)]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(Subcommand)]
enum Commands {
    /// Initialize ContextOS in current directory
    Init {
        #[arg(short, long)]
        name: Option<String>,
        
        #[arg(short, long)]
        id: Option<String>,
    },
    
    /// Show project information
    Info,
    
    /// Ingest files into the index
    Ingest {
        paths: Vec<String>,
        
        #[arg(short, long)]
        tags: Vec<String>,
    },
    
    /// Query the context
    Query {
        query: String,
        
        #[arg(short = 'k', long, default_value = "10")]
        top_k: usize,
    },
    
    /// Start MCP server
    Serve {
        #[arg(short, long, default_value = "8765")]
        port: u16,
    },
}

#[tokio::main]
async fn main() -> Result<()> {
    let cli = Cli::parse();
    
    match cli.command {
        Commands::Init { name, id } => {
            commands::init::run(name, id).await
        }
        Commands::Info => {
            commands::info::run().await
        }
        Commands::Ingest { paths, tags } => {
            commands::ingest::run(paths, tags).await
        }
        Commands::Query { query, top_k } => {
            commands::query::run(query, top_k).await
        }
        Commands::Serve { port } => {
            commands::serve::run(port).await
        }
    }
}
