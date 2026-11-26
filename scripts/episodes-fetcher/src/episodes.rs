// episodes.rs — top-level orchestration.
//
// 1. Fetch the live RSS feed.
// 2. Parse out episode records.
// 3. Hit iTunes Lookup API; merge results into the on-disk Apple cache.
// 4. Write data/parsed_episodes.json (lean client index) +
//    data/episode_descriptions.json (build-only full show notes).

use crate::apple_cache::{self, Cache};
use crate::http;
use crate::itunes::{self, AppleEntry};
use crate::json::Value;
use crate::rss::{self, Episode};
use std::collections::{BTreeMap, HashSet};
use std::path::{Path, PathBuf};

pub const RSS_URL: &str = "https://anchor.fm/s/4431c4ac/podcast/rss";
pub const USER_AGENT: &str = "bbb-marketing/1.0";

#[derive(Debug)]
pub struct FetchOutcome {
    pub episodes: Vec<Episode>,
    pub apple_fresh: usize,
    pub apple_total: usize,
}

pub fn fetch_all(repo_root: &Path) -> Result<FetchOutcome, String> {
    let body = http::get(RSS_URL, 20, USER_AGENT)
        .map_err(|e| format!("rss fetch failed: {e}"))?;
    let xml = std::str::from_utf8(&body)
        .map_err(|e| format!("rss not utf-8: {e}"))?;
    let episodes = rss::parse(xml);
    if episodes.is_empty() {
        return Err("feed parsed but no episodes found".into());
    }

    let cache_path = repo_root.join("data/apple_episode_ids.json");
    let mut cache = apple_cache::load(&cache_path);
    let fresh: Cache = itunes::fetch();
    let apple_fresh = fresh.len();
    let merged = merge_caches(&cache, &fresh);
    if merged != cache {
        apple_cache::save(&cache_path, &merged)
            .map_err(|e| format!("apple cache save failed: {e}"))?;
        cache = merged;
    }
    let apple_total = cache.len();

    let slugs = assign_slugs(&episodes);
    write_episodes_json(&repo_root.join("data/parsed_episodes.json"), &episodes, &slugs)?;
    write_descriptions_json(&repo_root.join("data/episode_descriptions.json"), &episodes)?;

    Ok(FetchOutcome {
        episodes,
        apple_fresh,
        apple_total,
    })
}

fn merge_caches(prev: &Cache, fresh: &Cache) -> Cache {
    let mut out: Cache = prev.clone();
    for (k, v) in fresh {
        out.insert(k.clone(), v.clone());
    }
    out
}

fn slugify(title: &str) -> String {
    let mut out = String::new();
    let mut last_dash = true;
    for ch in title.chars() {
        if ch.is_ascii_alphanumeric() {
            out.push(ch.to_ascii_lowercase());
            last_dash = false;
        } else if !last_dash {
            out.push('-');
            last_dash = true;
        }
    }
    while out.ends_with('-') {
        out.pop();
    }
    if out.is_empty() {
        "episode".to_string()
    } else {
        out
    }
}

fn assign_slugs(episodes: &[Episode]) -> Vec<String> {
    let total = episodes.len();
    let mut out = vec![String::new(); total];
    let mut used = HashSet::with_capacity(total);
    // Assign oldest -> newest so existing episode URLs never shift on new drops.
    for i in (0..total).rev() {
        let ep_num = total - i;
        let base = slugify(&episodes[i].title);
        let slug = if used.insert(base.clone()) {
            base
        } else {
            let suffixed = format!("{base}-{ep_num}");
            used.insert(suffixed.clone());
            suffixed
        };
        out[i] = slug;
    }
    out
}

fn plain_excerpt(raw: &str, max_chars: usize) -> String {
    let mut text = String::with_capacity(raw.len().min(512));
    let mut in_tag = false;
    let mut prev_space = true;
    for ch in raw.chars() {
        if ch == '<' {
            in_tag = true;
            if !prev_space {
                text.push(' ');
                prev_space = true;
            }
            continue;
        }
        if ch == '>' {
            in_tag = false;
            continue;
        }
        if in_tag {
            continue;
        }
        if ch.is_whitespace() {
            if !prev_space {
                text.push(' ');
                prev_space = true;
            }
        } else {
            text.push(ch);
            prev_space = false;
        }
    }
    let decoded = text
        .replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
        .replace("&lt;", "<")
        .replace("&gt;", ">");
    let trimmed = decoded.split_whitespace().collect::<Vec<_>>().join(" ");
    if trimmed.chars().count() <= max_chars {
        return trimmed;
    }
    let mut cut: String = trimmed.chars().take(max_chars).collect();
    if let Some(sp) = cut.rfind(' ') {
        if sp > max_chars / 2 {
            cut.truncate(sp);
        }
    }
    cut.push('…');
    cut
}

fn write_episodes_json(path: &PathBuf, episodes: &[Episode], slugs: &[String]) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        std::fs::create_dir_all(parent).map_err(|e| format!("create_dir_all failed: {e}"))?;
    }
    let mut arr = Vec::with_capacity(episodes.len());
    for (ep, slug) in episodes.iter().zip(slugs.iter()) {
        let mut obj = BTreeMap::new();
        obj.insert("title".to_string(), Value::Str(ep.title.clone()));
        obj.insert("slug".to_string(), Value::Str(slug.clone()));
        obj.insert("link".to_string(), Value::Str(ep.link.clone()));
        obj.insert("pub".to_string(), Value::Str(ep.pub_date.clone()));
        obj.insert("duration".to_string(), Value::Str(ep.duration.clone()));
        obj.insert("guid".to_string(), Value::Str(ep.guid.clone()));
        obj.insert("audio".to_string(), Value::Str(ep.audio_url.clone()));
        obj.insert("audio_type".to_string(), Value::Str(ep.audio_type.clone()));
        obj.insert("image".to_string(), Value::Str(ep.image_url.clone()));
        obj.insert("excerpt".to_string(), Value::Str(plain_excerpt(&ep.description, 180)));
        arr.push(Value::Obj(obj));
    }
    let mut root = BTreeMap::new();
    root.insert("episodes".to_string(), Value::Arr(arr));
    root.insert("total".to_string(), Value::Int(episodes.len() as i64));
    let val = Value::Obj(root);
    std::fs::write(path, format!("{val}")).map_err(|e| format!("write failed: {e}"))
}

fn write_descriptions_json(path: &PathBuf, episodes: &[Episode]) -> Result<(), String> {
    let mut root = BTreeMap::new();
    for ep in episodes {
        if !ep.guid.is_empty() && !ep.description.is_empty() {
            root.insert(ep.guid.clone(), Value::Str(ep.description.clone()));
        }
    }
    let val = Value::Obj(root);
    std::fs::write(path, format!("{val}")).map_err(|e| format!("write failed: {e}"))
}

#[allow(dead_code)]
fn _typecheck(_: AppleEntry) {}
