use super::*;
use ed25519_dalek::{Signer, SigningKey};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    fs,
    os::unix::fs::DirBuilderExt,
    path::PathBuf,
    sync::atomic::{AtomicUsize, Ordering},
};

struct Fixture(PathBuf, Cache);
impl Drop for Fixture {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}
fn key() -> SigningKey {
    SigningKey::from_bytes(&[7; 32])
}
fn fixture() -> Fixture {
    static NEXT: AtomicUsize = AtomicUsize::new(0);
    let dir = std::env::temp_dir().join(format!(
        "devstation-{}-{}",
        std::process::id(),
        NEXT.fetch_add(1, Ordering::Relaxed)
    ));
    fs::DirBuilder::new().mode(0o700).create(&dir).unwrap();
    let cache = Cache::new(dir.clone(), "test", key().verifying_key().to_bytes()).unwrap();
    Fixture(dir, cache)
}
fn data(rev: u64) -> Value {
    let mut d: Value = serde_json::from_str(include_str!("builtin.json")).unwrap();
    d["revision"] = json!(rev);
    d
}
fn sign(catalog: Value) -> Vec<u8> {
    let payload = json!({"issued":100,"expires":200,"catalog":catalog}).to_string();
    let sha = format!("{:x}", Sha256::digest(payload.as_bytes()));
    let signature = key().sign(format!("ai-devstation/catalog/v1\ntest\n{sha}").as_bytes());
    serde_json::to_vec(&json!({"key_id":"test","payload":payload,"sha256":sha,"signature":signature.to_bytes().to_vec()})).unwrap()
}
#[test]
fn profiles_have_distinct_scopes() {
    let c = Catalog::builtin();
    c.validate().unwrap();
    let ids = |id| {
        c.members(id)
            .unwrap()
            .into_iter()
            .map(|i| i.id.as_str())
            .collect::<Vec<_>>()
    };
    assert_eq!(ids("essential"), ["git", "python3", "venv"]);
    assert!(ids("openclaw").contains(&"gateway"));
    assert!(!ids("openclaw").contains(&"adaptive"));
    let all = ids("adaptive");
    assert_eq!(all.len(), 12);
    assert!(!all.contains(&"code"));
    assert_eq!(all.iter().collect::<HashSet<_>>().len(), 12);
    assert!(c.item("code").unwrap().dependencies.is_empty());
    assert!(c.members("invalid").is_err());
}
#[test]
fn editor_search_keeps_unknown_separate_from_missing() {
    let c = Catalog::builtin();
    let mut facts = HashMap::new();
    assert!(c.search("code", None, Some(false), &facts).is_empty());
    assert!(c.search("source code", None, None, &facts)[0]
        .observation
        .is_none());
    facts.insert(
        "code".into(),
        Observation {
            installed: Some(false),
            candidate: Some("1".into()),
            checked_at: Some(42),
            ..Default::default()
        },
    );
    let cards = c.search(" VS CODE ", Some("editor"), Some(false), &facts);
    assert_eq!(cards.len(), 1);
    assert_eq!(cards[0].observation.unwrap().checked_at, Some(42));
    assert_eq!(cards[0].item.icon, "code");
    assert_eq!(c.search("CÓDIGO", None, None, &facts).len(), 1);
    assert!(c.search("code", Some("base"), None, &facts).is_empty());
}
#[test]
fn signed_refresh_reopen_and_offline_fallback() {
    let f = fixture();
    assert!(matches!(f.1.latest(), Err(Error::Empty)));
    f.1.refresh(&sign(data(2)), 100).unwrap();
    let mut d = data(3);
    d["items"][0]["pt"] = json!("Usar Git");
    d["profiles"][0]["items"] = json!(["git", "venv", "gh"]);
    let bytes = sign(d);
    let c = f.1.refresh(&bytes, 120).unwrap();
    assert_eq!(c.item("git").unwrap().pt, "Usar Git");
    assert_eq!(c.members("essential").unwrap().len(), 4);
    f.1.refresh(&bytes, 130).unwrap();
    let cache = Cache::new(f.0.clone(), "test", key().verifying_key().to_bytes()).unwrap();
    assert_eq!(cache.latest().unwrap().checked_at, 130);
    assert_eq!(cache.fallback().unwrap().catalog.revision(), 2);
    assert!(matches!(
        cache.refresh(&sign(data(2)), 150),
        Err(Error::Revision)
    ));
    assert!(matches!(
        cache.refresh(&sign(data(3)), 160),
        Err(Error::Revision)
    ));
    assert_eq!(cache.latest().unwrap().catalog.revision(), 3);
}
#[test]
fn rejects_untrusted_or_modified_envelopes() {
    let f = fixture();
    for (field, value, error) in [
        ("key_id", json!("other"), Error::Key),
        ("payload", json!("changed"), Error::Digest),
        ("signature", json!(vec![0; 64]), Error::Signature),
    ] {
        let mut e: Value = serde_json::from_slice(&sign(data(2))).unwrap();
        e[field] = value;
        assert_eq!(
            f.1.refresh(e.to_string().as_bytes(), 100).err(),
            Some(error)
        );
    }
    assert!(matches!(
        Cache::new(f.0.clone(), "test", [0; 32]),
        Err(Error::Key)
    ));
    assert!(matches!(
        f.1.refresh(&vec![0; 131073], 100),
        Err(Error::Format)
    ));
    assert!(matches!(f.1.latest(), Err(Error::Empty)));
}
#[test]
fn expired_future_and_old_data_cannot_refresh() {
    let f = fixture();
    for t in [99, 200, 201] {
        assert!(matches!(f.1.refresh(&sign(data(2)), t), Err(Error::Time)));
    }
    assert!(matches!(
        f.1.refresh(&sign(data(1)), 150),
        Err(Error::Revision)
    ));
}
#[test]
fn signed_invalid_data_never_replaces_last_good() {
    let f = fixture();
    f.1.refresh(&sign(data(2)), 110).unwrap();
    for (path, value) in [
        ("/format", json!(2)),
        ("/platforms/0", json!("other")),
        ("/items/1/id", json!("git")),
        ("/items/0/origin", json!("apt:other")),
        ("/items/0/dependencies", json!(["gh"])),
        ("/items/0/dependencies", json!(["unknown"])),
        ("/profiles/0/items", json!(["gateway", "venv", "git"])),
        ("/profiles/2/items", json!(["git"])),
        ("/items/1/pt", json!("")),
    ] {
        let mut d = data(3);
        *d.pointer_mut(path).unwrap() = value;
        assert!(f.1.refresh(&sign(d), 120).is_err(), "{path}");
        assert_eq!(f.1.latest().unwrap().catalog.revision(), 2);
    }
    let mut d = data(3);
    d["items"][0]["command"] = json!("unrecognized");
    assert!(matches!(f.1.refresh(&sign(d), 130), Err(Error::Format)));
}
#[test]
fn pending_write_or_corruption_blocks_overwrite() {
    let f = fixture();
    f.1.refresh(&sign(data(2)), 100).unwrap();
    let path = f.0.join("catalog.pending");
    fs::write(&path, "busy").unwrap();
    assert!(matches!(f.1.refresh(&sign(data(3)), 120), Err(Error::Busy)));
    assert_eq!(fs::read_to_string(&path).unwrap(), "busy");
    fs::remove_file(path).unwrap();
    fs::write(f.0.join("catalog.json"), "{").unwrap();
    assert!(matches!(
        f.1.refresh(&sign(data(3)), 120),
        Err(Error::Storage)
    ));
}
#[test]
fn damaged_signature_still_allows_previous_snapshot() {
    let f = fixture();
    for i in [2, 3] {
        f.1.refresh(&sign(data(i)), 110).unwrap();
    }
    let path = f.0.join("catalog.json");
    let mut v: Value = serde_json::from_slice(&fs::read(&path).unwrap()).unwrap();
    v["latest"]["envelope"]["signature"] = json!([]);
    fs::write(path, v.to_string()).unwrap();
    assert!(matches!(f.1.latest(), Err(Error::Signature)));
    assert_eq!(f.1.fallback().unwrap().catalog.revision(), 2);
}

#[test]
fn expired_snapshot_is_readable_but_revalidation_needs_current_dates() {
    let f = fixture();
    let bytes = sign(data(2));
    f.1.refresh(&bytes, 150).unwrap();
    assert!(matches!(f.1.refresh(&bytes, 201), Err(Error::Time)));
    let old = f.1.latest().unwrap();
    assert_eq!((old.checked_at, old.expires), (150, 200));
    assert!(matches!(f.1.fallback(), Err(Error::Empty)));
}

#[test]
fn arbitrary_selection_reports_cycle_before_planning() {
    let mut c = Catalog::builtin();
    c.0.items
        .iter_mut()
        .find(|i| i.id == "git")
        .unwrap()
        .dependencies
        .push("gh".into());
    assert!(matches!(c.resolve(&["git".into()]),Err(Error::Cycle(id)) if id=="git"));
}
