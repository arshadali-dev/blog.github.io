(function () {
  'use strict';

  var layout = document.querySelector('.post-reading-layout');
  if (!layout) return;
  var content = layout.querySelector('.post-content');
  var outline = layout.querySelector('.post-outline');
  if (!content || !outline) return;

  var headings = Array.from(content.querySelectorAll('h2, h3')).filter(function (heading) {
    return heading.textContent.trim() && !heading.closest('[hidden], [aria-hidden="true"]');
  });
  if (headings.length < 2) return;

  var details = outline.querySelector('details');
  var navigation = outline.querySelector('nav');
  var list = navigation.querySelector('ol');
  var desktop = window.matchMedia('(min-width: 1200px)');
  var links = [];
  var sectionItem;
  var subsectionList;
  var activeIndex = -1;
  var scheduled = false;

  headings.forEach(function (heading, index) {
    if (!heading.id) {
      var id = 'post-section-' + (index + 1);
      while (document.getElementById(id)) id += '-section';
      heading.id = id;
    }
    if (!heading.hasAttribute('tabindex')) heading.tabIndex = -1;

    var item = document.createElement('li');
    var link = document.createElement('a');
    link.href = '#' + encodeURIComponent(heading.id);
    link.textContent = heading.textContent.trim().replace(/\s+/g, ' ');
    item.appendChild(link);
    links.push(link);

    if (heading.tagName === 'H3' && sectionItem) {
      if (!subsectionList) {
        subsectionList = document.createElement('ol');
        sectionItem.appendChild(subsectionList);
      }
      subsectionList.appendChild(item);
    } else {
      list.appendChild(item);
      if (heading.tagName === 'H2') {
        sectionItem = item;
        subsectionList = null;
      }
    }

    link.addEventListener('click', function () {
      var ancestor = heading.parentElement;
      while (ancestor && ancestor !== content) {
        if (ancestor.tagName === 'DETAILS') ancestor.open = true;
        ancestor = ancestor.parentElement;
      }
      if (!desktop.matches) details.open = false;
      heading.focus({ preventScroll: true });
    });
  });

  function updateActive() {
    scheduled = false;
    var current = 0;
    var atBottom = Math.ceil(window.scrollY + window.innerHeight) >=
      document.documentElement.scrollHeight - 2;
    headings.forEach(function (heading, index) {
      if (heading.getClientRects().length &&
          (heading.getBoundingClientRect().top <= 96 || atBottom)) current = index;
    });
    var link = links[current];
    if (current !== activeIndex) {
      if (activeIndex >= 0) links[activeIndex].removeAttribute('aria-current');
      activeIndex = current;
      link.setAttribute('aria-current', 'location');
    }

    if (desktop.matches && details.open) {
      var linkBounds = link.getBoundingClientRect();
      var navBounds = navigation.getBoundingClientRect();
      if (linkBounds.top < navBounds.top) {
        navigation.scrollTop += linkBounds.top - navBounds.top;
      } else if (linkBounds.bottom > navBounds.bottom) {
        navigation.scrollTop += linkBounds.bottom - navBounds.bottom;
      }
    }
  }

  function scheduleUpdate() {
    if (scheduled) return;
    scheduled = true;
    window.requestAnimationFrame(updateActive);
  }

  function positionOutline() {
    if (desktop.matches) {
      layout.appendChild(outline);
    } else {
      var insertionPoint = headings[0];
      while (insertionPoint.parentElement !== content) insertionPoint = insertionPoint.parentElement;
      content.insertBefore(outline, insertionPoint);
    }
    details.open = desktop.matches;
    scheduleUpdate();
  }

  outline.hidden = false;
  layout.closest('article').classList.add('has-post-outline');
  positionOutline();
  desktop.addEventListener('change', positionOutline);
  details.addEventListener('toggle', scheduleUpdate);
  window.addEventListener('scroll', scheduleUpdate, { passive: true });
  window.addEventListener('resize', scheduleUpdate);
  window.addEventListener('hashchange', scheduleUpdate);
  updateActive();
})();
