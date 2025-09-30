use anyhow::Result;
use ignore::WalkBuilder;
use std::path::{Path, PathBuf};

pub struct FileWalker {
    root: PathBuf,
    patterns: Vec<String>,
    exclude_patterns: Vec<String>,
}

impl FileWalker {
    pub fn new(root: impl Into<PathBuf>) -> Self {
        Self {
            root: root.into(),
            patterns: vec![],
            exclude_patterns: vec![],
        }
    }

    pub fn with_patterns(mut self, patterns: Vec<String>) -> Self {
        self.patterns = patterns;
        self
    }

    pub fn with_exclude(mut self, exclude: Vec<String>) -> Self {
        self.exclude_patterns = exclude;
        self
    }

    pub fn walk(&self) -> Result<Vec<PathBuf>> {
        let mut files = Vec::new();

        let walker = WalkBuilder::new(&self.root)
            .hidden(false)
            .git_ignore(true)
            .build();

        for entry in walker {
            let entry = entry?;
            let path = entry.path();

            if !path.is_file() {
                continue;
            }

            if self.is_excluded(path) {
                continue;
            }

            if !self.patterns.is_empty() && !self.matches_patterns(path) {
                continue;
            }

            files.push(path.to_path_buf());
        }

        Ok(files)
    }

    fn is_excluded(&self, path: &Path) -> bool {
        let path_str = path.to_string_lossy();

        for pattern in &self.exclude_patterns {
            let clean = clean_pattern(pattern);
            if !clean.is_empty() && path_str.contains(&clean) {
                return true;
            }
        }

        false
    }

    fn matches_patterns(&self, path: &Path) -> bool {
        if self.patterns.is_empty() {
            return true;
        }

        let path_str = path.to_string_lossy();

        for pattern in &self.patterns {
            let clean = clean_pattern(pattern);
            if clean.is_empty() || path_str.contains(&clean) {
                return true;
            }
        }

        false
    }
}

fn clean_pattern(pattern: &str) -> String {
    let trimmed = pattern.trim_matches('*');
    let trimmed = trimmed.trim_start_matches("./");
    let mut cleaned = String::with_capacity(trimmed.len());

    for ch in trimmed.chars() {
        if ch != '*' {
            cleaned.push(ch);
        }
    }

    let mut result = String::with_capacity(cleaned.len());
    let mut prev_was_sep = false;

    for ch in cleaned.chars() {
        if ch == '/' {
            if prev_was_sep {
                continue;
            }
            prev_was_sep = true;
        } else {
            prev_was_sep = false;
        }
        result.push(ch);
    }

    result
}
