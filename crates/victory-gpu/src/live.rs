//! Switches of the layer read once from the environment (the part of ReVIctory's `live.rs` that the
//! thread-splitting of big lists needs; ours has no menu to change them while the title runs).

/// A boolean switch named by an environment variable: on if it is `1`.
pub(crate) struct LiveBool {
    name: &'static str,
    value: std::sync::OnceLock<bool>,
}

impl LiveBool {
    pub(crate) const fn new(name: &'static str) -> Self {
        Self { name, value: std::sync::OnceLock::new() }
    }

    pub(crate) fn get(&self) -> bool {
        *self.value.get_or_init(|| std::env::var_os(self.name).is_some_and(|v| v == "1"))
    }
}

/// A big list translated by several threads (`crate::list::thin`, `Recording::split`;
/// `VICTORY_THIN_SPLIT=1`): with `SPLIT_MIN` or more pieces of a direct list queued behind its
/// translating thread, another thread takes the later ones into a list of its own.
pub(crate) static THIN_SPLIT: LiveBool = LiveBool::new("VICTORY_THIN_SPLIT");
/// What the title set, followed from a list's words, compared with the translating thread's state
/// where each piece begins (`VICTORY_THIN_SPLIT_CHECK=1`; nothing is split by it).
pub(crate) static THIN_SPLIT_CHECK: LiveBool = LiveBool::new("VICTORY_THIN_SPLIT_CHECK");
