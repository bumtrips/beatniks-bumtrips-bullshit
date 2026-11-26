// rss.rs — minimal RSS/XML parser for Anchor.fm feeds.
//
// We don't need a full XML parser — we need `<item>` blocks and five
// fields from inside them (title, link, pubDate, duration, guid).
// Strategy: split the document on `<item>`, then for each block locate
// the first matching tag (handling itunes:duration via a fallback to
// local-name scan) and read its text content until the matching close
// tag or self-close. Tolerates attribute-bearing open tags, CDATA, and
// XML comments inside items — the upstream feed is well-formed enough
// that none of those matter in practice.

#[derive(Debug, Clone, PartialEq)]
pub struct Episode {
    pub title: String,
    pub link: String,
    pub pub_date: String,
    pub duration: String,
    pub guid: String,
}

pub fn parse(xml: &str) -> Vec<Episode> {
    let mut out = Vec::new();
    let mut start = 0usize;
    while let Some(rel) = find_after(xml, "<item>", start) {
        let item_start = rel;
        let item_end = match find_after(xml, "</item>", item_start) {
            Some(p) => p,
            None => break,
        };
        let block = &xml[item_start..item_end];
        let title = grab(block, "title").unwrap_or_else(|| "(untitled)".into());
        let link = grab(block, "link").unwrap_or_default();
        if title.is_empty() || link.is_empty() {
            start = item_end;
            continue;
        }
        let pub_date = grab(block, "pubDate").unwrap_or_default();
        let duration = grab_ns(block, "itunes:duration", "duration").unwrap_or_default();
        let guid = grab(block, "guid").unwrap_or_default();
        out.push(Episode {
            title,
            link,
            pub_date,
            duration,
            guid,
        });
        start = item_end;
    }
    out
}

fn find_after(haystack: &str, needle: &str, from: usize) -> Option<usize> {
    haystack[from..]
        .find(needle)
        .map(|p| from + p + needle.len())
}

fn strip_cdata(s: &str) -> String {
    if let Some(start) = s.find("<![CDATA[") {
        if let Some(end) = s.find("]]>") {
            return s[start + 9..end].to_string();
        }
    }
    s.to_string()
}

fn grab(block: &str, tag: &str) -> Option<String> {
    let prefix = format!("<{tag}");
    let close = format!("</{tag}>");
    let mut search_from = 0;
    while let Some(rel) = block[search_from..].find(&prefix) {
        let open_pos = search_from + rel;
        let after_name = open_pos + prefix.len();
        let next_byte = block.as_bytes().get(after_name).copied();
        if matches!(next_byte, Some(b'>') | Some(b' ') | Some(b'\t') | Some(b'\n') | Some(b'\r')) {
            let gt_rel = block[after_name..].find('>')?;
            let tag_end = after_name + gt_rel;
            if block.as_bytes().get(tag_end.saturating_sub(1)) == Some(&b'/') {
                return None;
            }
            let content_start = tag_end + 1;
            let close_pos = block[content_start..].find(&close)? + content_start;
            let raw = &block[content_start..close_pos];
            return Some(strip_cdata(raw).trim().to_string());
        }
        search_from = after_name;
    }
    None
}

fn grab_ns(block: &str, primary: &str, fallback: &str) -> Option<String> {
    if let Some(v) = grab(block, primary) {
        return Some(v);
    }
    if primary != fallback {
        if let Some(v) = grab(block, fallback) {
            return Some(v);
        }
    }
    // Last-ditch: scan for <*duration> by local-name.
    let needle = ":duration>";
    if let Some(p) = block.find(needle) {
        let after = p + needle.len();
        if let Some(rel_end) = block[after..].find("</") {
            return Some(block[after..after + rel_end].trim().to_string());
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_two_items() {
        let xml = r#"<rss><channel>
            <item><title>A</title><link>L1</link><pubDate>P1</pubDate>
              <itunes:duration>10</itunes:duration><guid>G1</guid></item>
            <item><title>B</title><link>L2</link><pubDate>P2</pubDate>
              <duration>20</duration><guid>G2</guid></item>
        </channel></rss>"#;
        let eps = parse(xml);
        assert_eq!(eps.len(), 2);
        assert_eq!(eps[0].title, "A");
        assert_eq!(eps[0].duration, "10");
        assert_eq!(eps[1].title, "B");
        assert_eq!(eps[1].duration, "20");
    }

    #[test]
    fn parses_attributed_guid_and_cdata_without_prefix_collision() {
        let xml = r#"<rss><channel>
            <item>
              <guidfoo>wrong</guidfoo>
              <title><![CDATA[Hello World]]></title>
              <link>https://podcasters.spotify.com/pod/show/x/episodes/y</link>
              <pubDate>Thu, 01 Oct 2026 08:10:59 GMT</pubDate>
              <itunes:duration>00:39:10</itunes:duration>
              <guid isPermaLink="false">abc-123-guid</guid>
            </item>
        </channel></rss>"#;
        let eps = parse(xml);
        assert_eq!(eps.len(), 1);
        assert_eq!(eps[0].title, "Hello World");
        assert_eq!(eps[0].guid, "abc-123-guid");
    }
}
