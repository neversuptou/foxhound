//! A patch site in the title's image: its bytes are compared first and only a match is rewritten
//! (the part of ReVIctory's `resolution.rs` the range-allocator fixes need).

/// Where in the image, what for, and the bytes expected there.
pub struct Site {
    pub at: usize,
    pub what: &'static str,
    pub bytes: &'static [u8],
}

/// Writes `fixed` over `site`'s bytes in the image of `size` bytes at `base`, if they are the ones
/// expected.
///
/// # Safety
/// The image stays mapped and no thread runs the bytes being written.
#[cfg(windows)]
pub unsafe fn write(base: usize, size: usize, site: &Site, fixed: &[u8]) -> crate::frame_rate::Patched {
    use crate::frame_rate::Patched;
    use windows_sys::Win32::System::Diagnostics::Debug::FlushInstructionCache;
    use windows_sys::Win32::System::Memory::{PAGE_EXECUTE_READWRITE, VirtualProtect};
    use windows_sys::Win32::System::Threading::GetCurrentProcess;
    let len = site.bytes.len();
    if fixed.len() != len || site.at.checked_add(len).is_none_or(|end| end > size) {
        return Patched::Failed("outside the image");
    }
    let at = base + site.at;
    // SAFETY: inside the mapped image (checked above).
    let there = unsafe { std::slice::from_raw_parts(at as *const u8, len) };
    if there != site.bytes {
        return Patched::Differs;
    }
    let mut old = 0;
    // SAFETY: the site's bytes, made writable for this and put back.
    unsafe {
        if VirtualProtect(at as *const _, len, PAGE_EXECUTE_READWRITE, &mut old) == 0 {
            return Patched::Failed("Windows would not make it writable");
        }
        std::ptr::copy_nonoverlapping(fixed.as_ptr(), at as *mut u8, len);
        VirtualProtect(at as *const _, len, old, &mut old);
        FlushInstructionCache(GetCurrentProcess(), at as *const _, len);
    }
    Patched::Done
}
