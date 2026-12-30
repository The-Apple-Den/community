"use strict";

// The static HTML table supplies the data for the lookup, chart marker and role links.
(() => {
  const byId = id => document.getElementById(id);
  const rows = Array.from(document.querySelectorAll('tbody tr'), row => {
    const [level, total, extra, role] = Array.from(row.cells, cell => cell.textContent.trim());
    return { level: Number(level), total, extra, role };
  });
  const roles = rows.filter(row => row.role);
  const input = byId('level');
  const lower = byId('lower');
  const higher = byId('higher');
  const marker = byId('marker');
  const label = byId('marker-label');
  const jump = byId('jump');
  const chart = document.querySelector('dialog');
  const announcement = byId('announcement');
  let lastLevel = 50;
  let timer;

  function announce(text) {
    clearTimeout(timer);
    timer = setTimeout(() => { announcement.textContent = text; }, 300);
  }

  function drawMarker(row) {
    const x = 3.92 * row.level + 44;
    const y = 187 - Number(row.total.replaceAll(',', '')) * 168 / 4000000;
    byId('indicator').setAttribute('transform', 'translate(' + x + ' ' + y + ')');
    byId('guide').setAttribute('d', 'M0 0V' + (187 - y));
    const size = byId('curve').getBoundingClientRect().width < 430 ? 19 : 14;
    label.textContent = row.role || 'Level ' + row.level;
    label.setAttribute('font-size', size);
    label.setAttribute('y', size * .35);
    const w = Math.ceil(label.getComputedTextLength()) + 24;
    const box = marker.querySelector('rect');
    box.setAttribute('width', w);
    box.setAttribute('x', -w / 2);
    box.setAttribute('height', size + 16);
    box.setAttribute('y', -(size + 16) / 2);
    const middle = Math.max(37 + w/2, Math.min(x, 548 - w/2));
    const offset = y < 125 ? -w/2 - 21 : middle - x;
    marker.setAttribute('transform', 'translate(' + offset + ' ' + (y < 125 ? 0 : -38) + ')');
  }

  function showLevel(voice = true) {
    const n = input.valueAsNumber;
    const valid = Number.isInteger(n) && n >= 1 && n <= rows.length;
    byId('error').hidden = valid;
    byId('readout').hidden = !valid;
    byId('indicator').style.display = valid ? '' : 'none';
    lower.setAttribute('aria-disabled', String(n === 1));
    higher.setAttribute('aria-disabled', String(n === rows.length));
    if (!valid) {
      input.setAttribute('aria-invalid', 'true');
      input.setAttribute('aria-describedby', 'error');
      if (voice) announce(byId('error').textContent);
      return;
    }
    input.removeAttribute('aria-invalid');
    input.removeAttribute('aria-describedby');
    lastLevel = n;
    const row = rows[n-1];
    const next = roles.find(item => item.level > n);
    const roleMessage = next ? 'Next role · ' + next.role + ' at level ' + next.level : 'Apple Chairman is the final XP milestone.';
    byId('total').textContent = row.total;
    byId('earned').textContent = row.role ? ' · ' + row.role : '';
    byId('gain').textContent = row.extra + ' XP from level ' + (n-1);
    byId('next').textContent = roleMessage;
    jump.firstChild.nodeValue = 'View level ' + n + ' in table ';
    jump.href = '#level-' + n;
    drawMarker(row);
    if (voice) {
      const earned = row.role ? ' You earn ' + row.role + '.' : '';
      announce('Level ' + n + '. ' + row.total + ' total XP. ' + byId('gain').textContent + '.' + earned + ' ' + roleMessage);
    }
  }

  function step(change) {
    if (input.validity.valid && (lastLevel + change < 1 || lastLevel + change > rows.length)) return;
    input.value = input.validity.valid ? lastLevel + change : lastLevel;
    showLevel();
  }
  lower.addEventListener('click', () => step(-1));
  higher.addEventListener('click', () => step(1));
  input.addEventListener('input', () => showLevel());
  input.addEventListener('focus', () => input.select());
  input.addEventListener('keydown', event => {
    if (event.key === 'Enter') {
      event.preventDefault();
      showLevel();
    }
    if (event.key === 'Escape') {
      input.value = lastLevel;
      showLevel();
      input.select();
    }
  });

  function syncRow() {
    const match = location.hash.match(/^#level-([1-9][0-9]{0,2})$/);
    if (!match || !rows[Number(match[1])-1]) return;
    clearTimeout(timer);
    announcement.textContent = '';
    input.value = match[1];
    showLevel(false);
    byId('level-' + match[1]).focus({ preventScroll:true });
  }

  byId('lookup').hidden = false;
  showLevel(false);
  syncRow();
  window.addEventListener('hashchange', syncRow);
  // Re-selecting the current role does not fire hashchange.
  document.querySelectorAll('.roles a, #jump').forEach(link => {
    link.addEventListener('click', event => {
      if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      if (link.hash === location.hash) syncRow();
    });
  });
  window.addEventListener('resize', () => drawMarker(rows[lastLevel-1]));

  const expand = byId('expand');
  if (typeof chart.showModal === 'function') {
    expand.setAttribute('aria-haspopup','dialog');
    expand.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      chart.showModal();
    });
    byId('close').addEventListener('click', () => chart.close());
    byId('read-table').addEventListener('click', () => chart.close());
    chart.addEventListener('click', event => {
      if (event.target !== chart) return;
      const rect = chart.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) chart.close();
    });
  }

  const section = document.querySelector('.table-section');
  const heading = document.querySelector('.table-header');
  const columns = document.querySelector('thead');
  function measureHeader() {
    const space = Math.ceil(heading.getBoundingClientRect().height);
    const height = space + Math.ceil(columns.getBoundingClientRect().height);
    section.classList.toggle('pinned', height < window.innerHeight * .33);
    section.style.setProperty('--heading-height', space + 'px');
    section.style.setProperty('--header-clearance', (height + 25) + 'px');
  }
  measureHeader();
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(measureHeader);
    observer.observe(heading);
    observer.observe(columns);
  }
  window.addEventListener('resize', measureHeader);
})();
