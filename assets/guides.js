// All content and fragment links are available without this enhancement.
(() => {
  const nav = document.querySelector('.index');
  const button = nav.querySelector('button');
  const list = nav.querySelector('ul');
  const links = Array.from(list.querySelectorAll('a'));
  const sections = links.map(link => document.getElementById(link.hash.slice(1)));
  const compact = matchMedia('(max-width:55rem)');

  function expand(open) {
    list.hidden = !open;
    button.setAttribute('aria-expanded', String(open));
  }

  function layout() {
    button.hidden = !compact.matches;
    nav.querySelector('h2').hidden = compact.matches;
    expand(!compact.matches);
  }

  button.addEventListener('click', () => expand(list.hidden));
  nav.addEventListener('keydown', event => {
    if (event.key === 'Escape' && compact.matches && !list.hidden) {
      expand(false);
      button.focus();
    }
  });
  list.addEventListener('click', event => {
    if (compact.matches && event.target.closest('a') &&
        !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) expand(false);
  });

  // Keep the section list in sync with scrolling, including short final sections.
  let selected;
  function highlight() {
    let active = 0;
    if (scrollY + innerHeight >= document.documentElement.scrollHeight - 2) {
      const target = sections.findIndex(section => '#' + section.id === location.hash);
      const inView = target >= 0 && sections[target].getBoundingClientRect().top >= -2;
      active = inView ? target : sections.length - 1;
    } else {
      for (let i = 1; i < sections.length; i++) {
        if (sections[i].getBoundingClientRect().top > 80) break;
        active = i;
      }
    }
    if (selected === links[active]) return;
    selected?.removeAttribute('aria-current');
    selected = links[active];
    selected.setAttribute('aria-current', 'location');
  }

  layout();
  highlight();
  compact.addEventListener('change', layout);
  window.addEventListener('scroll', highlight, {passive:true});
  window.addEventListener('hashchange', highlight);
  window.addEventListener('resize', highlight);
})();
