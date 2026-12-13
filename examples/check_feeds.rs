//! Explicit online diagnostic. Never part of the offline test suite.
fn main() {
    let now = std::time::Instant::now();
    let result = ai_devstation::releases::releases();
    let mut count = 0;
    for (id, feed) in result.as_object().unwrap() {
        if id == "time" {
            continue;
        }
        let ok = feed["latest"].is_string();
        count += usize::from(ok);
        println!("{id} {}", if ok { "OK" } else { "UNAVAILABLE" });
    }
    println!("{count}/7 · {} ms", now.elapsed().as_millis());
    if count != 7 {
        std::process::exit(1)
    }
}
