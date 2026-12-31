// Keep the full-size file link usable when clipboard access isn't available.
if (navigator.clipboard?.writeText) {
  for (const file of document.querySelectorAll('.file')) {
    const link = file.querySelector('.original');
    const button = file.querySelector('button');
    const status = file.querySelector('[role="status"]');
    if (!link || !button || !status) continue;
    button.hidden = false;
    let timer;
    button.addEventListener('click', async () => {
      clearTimeout(timer);
      try {
        await navigator.clipboard.writeText(link.href);
        status.textContent = 'Image link copied.';
        timer = setTimeout(() => { status.textContent = ''; }, 3500);
      } catch {
        status.textContent = 'Open the image and copy its address from your browser.';
      }
    });
  }
}
