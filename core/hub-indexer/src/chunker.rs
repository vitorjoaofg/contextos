pub struct Chunker {
    max_size: usize,
    overlap: usize,
}

impl Chunker {
    pub fn new(max_size: usize, overlap: usize) -> Self {
        Self { max_size, overlap }
    }

    pub fn chunk_text(&self, text: &str) -> Vec<String> {
        if text.len() <= self.max_size {
            return vec![text.to_string()];
        }

        let mut chunks = Vec::new();
        let mut start = 0;

        while start < text.len() {
            let end = (start + self.max_size).min(text.len());
            
            let chunk_end = if end < text.len() {
                text[start..end]
                    .rfind('\n')
                    .map(|pos| start + pos)
                    .unwrap_or(end)
            } else {
                end
            };

            chunks.push(text[start..chunk_end].to_string());

            if chunk_end >= text.len() {
                break;
            }

            start = chunk_end.saturating_sub(self.overlap);
            if start < chunk_end {
                start = chunk_end;
            }
        }

        chunks
    }

    pub fn chunk_code(&self, code: &str, _language: &str) -> Vec<String> {
        self.chunk_text(code)
    }
}
