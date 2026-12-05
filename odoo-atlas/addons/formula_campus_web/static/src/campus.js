(() => {
    const campus = document.querySelector('.fu-atlas[data-atlas-role="public"]');
    if (!campus) return;

    const top = campus.querySelector('.fu-top');
    const picker = campus.querySelector('.fu-portal-picker');
    const scrolled = () => top.classList.toggle('is-scrolled', window.scrollY > 12);
    scrolled();
    window.addEventListener('scroll', scrolled, { passive: true });

    document.addEventListener('pointerdown', (event) => {
        if (picker.open && !picker.contains(event.target)) picker.open = false;
    });
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && picker.open) {
            picker.open = false;
            picker.querySelector('summary').focus();
        }
    });

    const feedback = campus.querySelector('.fu-form-error[tabindex], .fu-status-result [role="status"]');
    feedback?.focus();

    // Keep the original POST controls and fields. Reset the submit UI on back navigation.
    for (const form of campus.querySelectorAll('form[data-submit-label]')) {
        const button = form.querySelector('button[type="submit"]');
        const text = button.querySelector('[data-submit-text]');
        const idleLabel = text.textContent;
        let pending = false;

        form.addEventListener('submit', (event) => {
            if (pending) {
                event.preventDefault();
            } else if (!event.defaultPrevented) {
                pending = true;
                button.disabled = true;
                text.textContent = form.dataset.submitLabel;
            }
        });
        window.addEventListener('pageshow', () => {
            pending = false;
            button.disabled = false;
            text.textContent = idleLabel;
        });
    }
})();
