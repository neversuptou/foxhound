//! The lazy-compare probe (`VICTORY_LAZY_PROBE=1`): the CPU side of the
//! largest copy in the card's memory is protected `PAGE_NOACCESS`, and the
//! pages the title's own CPU touches (read or write) are counted and left
//! readable. Every page faults at most once, nothing is merged differently:
//! the compare runs as before. The answer it gives (which share of a copy's
//! pages the title's CPU touches at all) decides whether a lazy compare —
//! comparing only touched pieces — would cut the compare volume, and by
//! how much. Counts include our own threads' touches (conservative: they
//! only overstate the touched share).

use std::sync::atomic::{AtomicBool, AtomicU32, Ordering};
use std::sync::OnceLock;
use windows_sys::Win32::System::Memory::{PAGE_NOACCESS, PAGE_READWRITE, VirtualProtect};

const PAGE: usize = 4096;
const PROBE_SECONDS: u64 = 150;

struct Probe {
    start: usize,
    /// Per page: low 16 bits are reads, high 16 are writes; 0: not touched.
    pages: Vec<AtomicU32>,
    done: AtomicBool,
}

static PROBE: OnceLock<Probe> = OnceLock::new();
static ENABLED: AtomicBool = AtomicBool::new(false);

/// Asks for the probe: the largest copy in the card's memory offers itself
/// at creation ([`crate::shadow`]); the first offer of 64 MiB or more wins
/// (`VICTORY_LAZY_PROBE=1`).
pub(crate) fn offer(start: usize, len: usize) {
    if !ENABLED.load(Ordering::Relaxed) {
        return;
    }
    if len < 64 << 20 {
        return;
    }
    let probe = Probe { start, pages: (0..len.div_ceil(PAGE)).map(|_| AtomicU32::new(0)).collect(), done: AtomicBool::new(false) };
    if PROBE.set(probe).is_err() {
        return;
    }
    // SAFETY: the copy's own CPU-side mapping; `PAGE_NOACCESS` faults the
    // title's CPU (and ours, once a page) into [`fault`] below.
    let ok = unsafe {
        VirtualProtect(start as *mut _, len, PAGE_NOACCESS, &mut 0)
    } != 0;
    tracing::info!(start = format_args!("{start:#x}"), len, ok, "the lazy-compare probe protects a carded copy's CPU side");
    if ok {
        std::thread::spawn(|| {
            std::thread::sleep(std::time::Duration::from_secs(PROBE_SECONDS));
            let Some(probe) = PROBE.get() else { return };
            if probe.done.swap(true, Ordering::Relaxed) {
                return;
            }
            // Everything readable again; the counters stay for the report.
            // SAFETY: the probe's own mapping.
            unsafe {
                VirtualProtect(probe.start as *mut _, probe.pages.len() * PAGE, PAGE_READWRITE, &mut 0)
            };
            let mut touched = 0usize;
            let mut reads = 0u64;
            let mut writes = 0u64;
            let mut mb = 0usize;
            for c in probe.pages.iter() {
                let v = c.load(Ordering::Relaxed);
                if v == 0 {
                    continue;
                }
                touched += 1;
                mb += (PAGE >> 20) as usize;
                reads += u64::from(v & 0xFFFF);
                writes += u64::from(v >> 16);
            }
            tracing::info!(
                pages = probe.pages.len(),
                touched,
                reads,
                writes,
                mb_touched = mb,
                mb_total = (probe.pages.len() * PAGE) >> 20,
                "the lazy-compare probe is done: the pages the title's CPU touched against all of the copy's pages"
            );
        });
    }
}

/// The VEH's ask (a `PAGE_NOACCESS` fault inside the probe's range): the
/// page is counted and made readable, once. Faults of our own threads count
/// too: they only overstate the touched share.
pub(crate) fn fault(at: usize, write: bool) -> bool {
    let Some(probe) = PROBE.get() else {
        return false;
    };
    if probe.done.load(Ordering::Relaxed) {
        return false;
    }
    let (start, pages) = (probe.start, probe.pages.len());
    if at < start || at >= start + pages * PAGE {
        return false;
    }
    let page = (at - start) / PAGE;
    let counter = &probe.pages[page];
    let bump: u32 = if write { 1 << 16 } else { 1 };
    counter.fetch_update(Ordering::Relaxed, Ordering::Relaxed, |v| Some(v.saturating_add(bump))).ok();
    // SAFETY: the probe's own page.
    unsafe {
        VirtualProtect((start + page * PAGE) as *mut _, PAGE, PAGE_READWRITE, &mut 0)
    };
    true
}

/// Whether the probe is asked for (`VICTORY_LAZY_PROBE=1`); read once, when
/// the first copy offers itself.
pub(crate) fn asked() -> bool {
    static ON: OnceLock<bool> = OnceLock::new();
    *ON.get_or_init(|| std::env::var_os("VICTORY_LAZY_PROBE").is_some_and(|v| v == "1"))
}

pub(crate) fn set_enabled() {
    ENABLED.store(true, Ordering::Relaxed);
}
