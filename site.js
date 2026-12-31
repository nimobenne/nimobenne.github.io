document.documentElement.classList.add('js');
addEventListener('DOMContentLoaded', () => {
  const tabs = [...document.querySelectorAll('[role=tab]')];
  const panels = tabs.map(tab => document.getElementById(tab.getAttribute('aria-controls')));
  const pick = (index, moved) => tabs.forEach((tab, i) => {
    tab.setAttribute('aria-selected', i === index);
    tab.tabIndex = i === index ? 0 : -1;
    panels[i].hidden = i !== index;
    panels[i].classList.toggle('switched', moved && i === index);
  });
  tabs.forEach((tab, i) => {
    panels[i].setAttribute('role', 'tabpanel');
    panels[i].setAttribute('aria-labelledby', tab.id);
    tab.addEventListener('click', () => pick(i, true));
    tab.addEventListener('keydown', event => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key];
      if (!step) return;
      event.preventDefault();
      const next = (i + step + tabs.length) % tabs.length;
      pick(next, true);
      tabs[next].focus();
    });
  });
  if (tabs.length) pick(0, false);
  // The chat links to single answers (#projects, #sell, #jobs, #story), so open the one in the address.
  const openLinked = () => {
    const index = panels.findIndex(panel => `#${panel.id}` === location.hash);
    if (index < 0) return;
    pick(index, false);
    panels[index].scrollIntoView();
  };
  openLinked();
  addEventListener('hashchange', openLinked);

  const nav = document.querySelector('.nav'), menu = document.querySelector('.menu');
  const toggle = open => { nav.classList.toggle('open', open); menu.setAttribute('aria-expanded', open); };
  menu.addEventListener('click', () => toggle(!nav.classList.contains('open')));
  nav.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (!link) return;
    if (tabs.length && link.hash === '#projects') pick(0, false);
    toggle(false);
  });

  // Hands the question to the WidgetAI chat, which lives in its own shadow root.
  const form = document.querySelector('.ask'), status = document.querySelector('.ask-status');
  if (!form) return; // Only the home page has the question box.
  form.addEventListener('submit', event => {
    event.preventDefault();
    const field = form.elements.question, text = field.value.trim();
    if (!text) return field.focus();
    const chat = document.querySelector('[data-widgetai]')?.shadowRoot;
    const input = chat?.querySelector('.input'), launcher = chat?.querySelector('.launcher');
    if (!input || !launcher) {
      status.textContent = 'The chat did not load. Please email me your question.';
      return;
    }
    status.textContent = '';
    if (launcher.getAttribute('aria-expanded') !== 'true') launcher.click();
    input.value = text;
    chat.querySelector('.form').requestSubmit();
    form.reset();
  });

  // On phones the floating chat button would sit on top of the question box.
  addEventListener('load', () => {
    const launcher = document.querySelector('[data-widgetai]')?.shadowRoot.querySelector('.launcher');
    if (launcher) new IntersectionObserver(([box]) => {
      launcher.style.visibility = box.isIntersecting && innerWidth <= 640 ? 'hidden' : '';
    }).observe(form);
  });
});
