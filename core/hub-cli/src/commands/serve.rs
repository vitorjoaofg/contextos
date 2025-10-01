use anyhow::{bail, Result};
use console::style;
use std::path::{Path, PathBuf};
use std::process::Stdio;
use tokio::process::Command;

use crate::utils::find_config;

pub async fn run(port: u16) -> Result<()> {
    let config_path = find_config()?;
    let server_dir = locate_server_dir()?;

    println!("{}", style("🛰  Starting ContextOS server...").cyan().bold());

    let mut attempts = build_command_candidates(&server_dir, port, &config_path);
    let mut last_error: Option<anyhow::Error> = None;

    while let Some(mut command) = attempts.pop() {
        match command.spawn() {
            Ok(mut child) => {
                let status = child.wait().await?;
                if status.success() {
                    return Ok(());
                }
                last_error = Some(anyhow::anyhow!("Server exited with status {}", status));
            }
            Err(err) => {
                last_error = Some(err.into());
                continue;
            }
        }
    }

    if let Some(err) = last_error {
        bail!(
            "Failed to start server. Ensure dependencies are installed: {}",
            err
        );
    }

    bail!("Unable to start server. No commands attempted.");
}

fn build_command_candidates(server_dir: &Path, port: u16, config_path: &Path) -> Vec<Command> {
    let mut commands = Vec::new();
    let port_str = port.to_string();
    let config = config_path.to_string_lossy().to_string();

    if server_dir.join("pyproject.toml").exists() {
        let mut poetry_cmd = Command::new("poetry");
        poetry_cmd
            .arg("run")
            .arg("python")
            .arg("-m")
            .arg("contextos.main")
            .env("CONTEXTOS_CONFIG_PATH", &config)
            .env("CONTEXTOS_PORT", &port_str)
            .current_dir(server_dir)
            .stdin(Stdio::inherit())
            .stdout(Stdio::inherit())
            .stderr(Stdio::inherit());
        commands.push(poetry_cmd);
    }

    for binary in ["python3", "python"] {
        let mut cmd = Command::new(binary);
        cmd.arg("-m")
            .arg("contextos.main")
            .env("CONTEXTOS_CONFIG_PATH", &config)
            .env("CONTEXTOS_PORT", &port_str)
            .current_dir(server_dir)
            .stdin(Stdio::inherit())
            .stdout(Stdio::inherit())
            .stderr(Stdio::inherit());
        commands.push(cmd);
    }

    commands.reverse();
    commands
}

fn locate_server_dir() -> Result<PathBuf> {
    if let Ok(path) = std::env::var("CONTEXTOS_SERVER_PATH") {
        let candidate = PathBuf::from(path);
        if candidate.exists() {
            return Ok(candidate);
        }
    }

    let mut current = std::env::current_dir()?;
    for _ in 0..5 {
        let candidate = current.join("server");
        if candidate.exists() {
            return Ok(candidate);
        }
        if !current.pop() {
            break;
        }
    }

    bail!(
        "Unable to locate ContextOS server directory. Set CONTEXTOS_SERVER_PATH environment variable."
    );
}
