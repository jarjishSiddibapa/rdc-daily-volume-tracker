// Interface effects for the Daily Volume Tracker. Loaded after app.js.
// Everything here is progressive: without it the pages behave as before.
const DVTFx = (() => {
    'use strict';

    const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // ── Hold to delete ───────────────────────────────────────────────────────
    const HOLD_MS = 1200;

    // Sets up the confirm button for one dialog. With hold=true it fires only
    // after being held down (pointer, Enter or Space); releasing cancels.
    function armConfirm(button, label, hold, onConfirm) {
        let timer = null;
        const set = text => { button.querySelector('span').textContent = text; };
        const release = () => {
            clearTimeout(timer);
            timer = null;
            button.classList.remove('is-holding');
            if (hold) set(`Hold to ${label.toLowerCase()}`);
        };
        const press = () => {
            if (timer) return;
            button.classList.add('is-holding');
            set('Keep holding…');
            timer = setTimeout(() => { release(); onConfirm(); }, HOLD_MS);
        };
        const isPressKey = e => e.key === 'Enter' || e.key === ' ';

        clearTimeout(Number(button.dataset.holdTimer));
        button.innerHTML = '<span></span>';
        button.classList.toggle('btn-hold', hold);
        button.classList.remove('is-holding');
        set(hold ? `Hold to ${label.toLowerCase()}` : label);

        button.onpointerdown = hold ? e => { if (e.button === 0) press(); } : null;
        button.onpointerup = button.onpointerleave = button.onpointercancel = button.onblur = hold ? release : null;
        button.oncontextmenu = hold ? e => e.preventDefault() : null;
        button.onkeydown = hold ? e => { if (isPressKey(e)) { e.preventDefault(); if (!e.repeat) press(); } } : null;
        button.onkeyup = hold ? e => { if (isPressKey(e)) { e.preventDefault(); release(); } } : null;
        // A click with detail 0 and no held key comes from assistive technology,
        // which cannot hold a button down, so it confirms directly.
        button.onclick = e => { if (!hold || e.detail === 0) { release(); onConfirm(); } };
        return release;
    }

    // ── KPI digits settle into place when a value changes ────────────────────
    function settle(el) {
        const target = el.textContent;
        if (el.dataset.settled === target || !/\d/.test(target)) return;
        el.dataset.settled = target;
        if (reduceMotion() || document.hidden) return;

        el.setAttribute('aria-label', target);
        const started = performance.now();
        const length = 520;
        const done = () => {
            if (el.dataset.settled === target) el.textContent = target;
            el.removeAttribute('aria-label');
        };
        const frame = now => {
            if (el.dataset.settled !== target) return;
            const locked = Math.floor(((now - started) / length) * target.length);
            if (locked >= target.length) { done(); return; }
            el.textContent = [...target]
                .map((ch, i) => (i < locked || !/\d/.test(ch)) ? ch : Math.floor(Math.random() * 10))
                .join('');
            requestAnimationFrame(frame);
        };
        requestAnimationFrame(frame);
        setTimeout(done, length + 100); // final value even if frames are paused
    }

    const settleKpis = () => document.querySelectorAll('.kpi-value').forEach(settle);

    // ── Button whose width follows its label ─────────────────────────────────
    function morph(button, icon, label) {
        if (!button) return;
        const before = button.offsetWidth;
        button.style.width = '';
        button.innerHTML = `<span class="material-icons-round">${icon}</span><span class="fx-label">${label}</span>`;
        const after = button.offsetWidth;
        if (reduceMotion() || !button.animate || before === after) return;
        button.animate([{ width: `${before}px` }, { width: `${after}px` }],
            { duration: 260, easing: 'cubic-bezier(.3,1.3,.5,1)' });
        button.querySelector('.fx-label').animate(
            [{ opacity: 0, transform: 'translateY(6px)' }, { opacity: 1, transform: 'none' }],
            { duration: 220, easing: 'ease-out' });
    }

    // ── Faded edges where a table or list scrolls further ────────────────────
    function updateFade(box) {
        const sideways = box.scrollWidth - box.clientWidth > 2;
        const size = sideways ? box.scrollWidth - box.clientWidth : box.scrollHeight - box.clientHeight;
        const at = sideways ? box.scrollLeft : box.scrollTop;
        box.classList.toggle('fx-fade-x', sideways);
        box.classList.toggle('fx-fade-y', !sideways && size > 2);
        box.style.setProperty('--fade-start', at > 2 ? '28px' : '0px');
        box.style.setProperty('--fade-end', size - at > 2 ? '28px' : '0px');
    }

    function watchFades() {
        const boxes = document.querySelectorAll('.table-container, .fx-scroll');
        if (!boxes.length || !window.ResizeObserver) return;
        const sizes = new ResizeObserver(entries => entries.forEach(entry => {
            const box = entry.target.closest('.table-container, .fx-scroll');
            if (box) updateFade(box);
        }));
        boxes.forEach(box => {
            box.addEventListener('scroll', () => updateFade(box), { passive: true });
            sizes.observe(box);
            if (box.firstElementChild) sizes.observe(box.firstElementChild);
        });
    }

    // ── Upload area that leans toward a dragged file ─────────────────────────
    function watchDropTarget() {
        const area = document.getElementById('uploadArea');
        const input = document.getElementById('targetFile');
        if (!area || !input) return;
        const hasFiles = e => [...(e.dataTransfer?.types || [])].includes('Files');
        const rest = () => {
            area.classList.remove('is-inviting', 'is-over');
            area.style.transform = '';
        };

        document.addEventListener('dragover', e => {
            if (!hasFiles(e)) return;
            e.preventDefault(); // stops the browser opening a mis-dropped file
            const r = area.getBoundingClientRect();
            const over = area.contains(e.target);
            area.classList.add('is-inviting');
            area.classList.toggle('is-over', over);
            if (!reduceMotion()) {
                const clamp = v => Math.max(-10, Math.min(10, v));
                area.style.transform = `translate(${clamp((e.clientX - r.left - r.width / 2) / 30)}px,` +
                    `${clamp((e.clientY - r.top - r.height / 2) / 30)}px)`;
            }
        });
        document.addEventListener('dragleave', e => { if (!e.relatedTarget) rest(); });
        document.addEventListener('drop', e => {
            if (!hasFiles(e)) return;
            e.preventDefault();
            rest();
            if (!area.contains(e.target)) return;
            const file = e.dataTransfer.files[0];
            if (!file || !/\.(xlsx|xls)$/i.test(file.name)) {
                showToast('Drop an .xlsx or .xls file', 'warning');
                return;
            }
            const picked = new DataTransfer();
            picked.items.add(file);
            input.files = picked.files;
            uploadTargets();
        });
    }

    // ── Daily volume slip ────────────────────────────────────────────────────
    let report = null;

    const num = value => Number(value || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 });
    const line = (name, value, strong) =>
        `<div class="slip-line${strong ? ' strong' : ''}"><span>${name}</span><i></i><b>${escHtml(String(value ?? '-'))}</b></div>`;

    function seal(pct) {
        const value = parseInt(pct, 10);
        if (isNaN(value)) return '';
        const [word, tone] = value >= 90 ? ['ON TRACK', 'good'] : value >= 60 ? ['WATCH', 'watch'] : ['BEHIND', 'low'];
        return `<div class="slip-seal ${tone}${value >= 100 ? ' shine' : ''}"><strong>${word}</strong>
            <span>${escHtml(String(pct))} of budget</span></div>`;
    }

    function slipMarkup(data) {
        const meta = data.meta;
        const ct = data.company_total;
        const areas = data.regions.filter(r => r.subtotal).map(r => {
            const s = r.subtotal;
            return `<tr><td>${escHtml(s.region_name)}</td><td>${num(s.daily_volume)}</td>
                <td>${num(s.mtd_volume)}</td><td>${escHtml(String(s.pct_extrap_vs_budget ?? '-'))}</td></tr>`;
        }).join('');
        return `
            <header>
                <strong>RDC CONCRETE</strong>
                <span>Daily volume slip</span>
                <span>Report date ${fmtDateXL(meta.report_date)}</span>
            </header>
            ${line('MTD days', meta.mtd_days)}
            ${line('Balance days', meta.balance_days)}
            ${line('Days in month', meta.days_in_month)}
            <h4>Company · ${fmtDateXL(meta.yesterday)} (CUM)</h4>
            ${line('Produced quantity', num(ct.daily_volume), true)}
            ${line('Invoiced quantity', num(ct.invoiced_qty), true)}
            ${line('Daily average', num(ct.daily_avg))}
            ${line('Required volume per day', num(ct.req_vol_day))}
            ${line('MTD volume', num(ct.mtd_volume), true)}
            ${line('Extrapolated volume', num(ct.extrapolated))}
            ${line('Budget / target', num(ct.target))}
            ${line('% extrapolation vs budget', ct.pct_extrap_vs_budget)}
            ${line('Last month volume', num(ct.last_month))}
            ${line('% vs last month', ct.pct_vs_last_month)}
            ${line('Last year volume', num(ct.last_year))}
            ${line('% vs last year', ct.pct_vs_last_year)}
            <h4>By area</h4>
            <table><thead><tr><th>Area</th><th>Produced</th><th>MTD</th><th>Budget %</th></tr></thead>
                <tbody>${areas}</tbody></table>
            ${line('Active plants', meta.active_plants)}
            ${line('Volume per plant', num(meta.vol_per_plant))}
            ${seal(ct.pct_extrap_vs_budget)}
            <footer>Printed ${fmtDateTimeXL(new Date())}</footer>`;
    }

    function setReport(data) {
        report = data;
        document.querySelectorAll('[data-slip]').forEach(button => { button.disabled = false; });
    }

    function openSlip() {
        if (!report) { showToast('The report is still loading', 'info'); return; }
        const opener = document.activeElement;
        const overlay = document.createElement('div');
        overlay.className = 'slip-overlay';
        overlay.innerHTML = `
            <div class="slip-machine" role="dialog" aria-modal="true" aria-label="Daily volume slip">
                <div class="slip-bar">
                    <span class="slip-lamp" aria-hidden="true"></span>
                    <span class="slip-status" role="status">Printing…</span>
                    <button type="button" class="btn btn-primary btn-sm" data-print>
                        <span class="material-icons-round">print</span> Print</button>
                    <button type="button" class="btn btn-outline btn-sm" data-close>Close</button>
                </div>
                <div class="slip-mouth"><article class="slip-paper">${slipMarkup(report)}</article></div>
            </div>`;
        document.body.appendChild(overlay);

        const status = overlay.querySelector('.slip-status');
        const lamp = overlay.querySelector('.slip-lamp');
        const printed = () => { status.textContent = 'Slip ready'; lamp.classList.add('ready'); };
        const paper = overlay.querySelector('.slip-paper');
        if (reduceMotion()) printed();
        else {
            paper.addEventListener('animationend', printed, { once: true });
            setTimeout(printed, 1900);
        }

        const onKey = e => {
            if (e.key === 'Escape') { close(); return; }
            if (e.key !== 'Tab') return;
            const items = [...overlay.querySelectorAll('button')];
            const next = (items.indexOf(document.activeElement) + (e.shiftKey ? -1 : 1) + items.length) % items.length;
            e.preventDefault();
            items[next].focus();
        };
        function close() {
            document.removeEventListener('keydown', onKey);
            document.body.classList.remove('printing-slip');
            overlay.remove();
            if (opener && opener.focus) opener.focus();
        }
        document.addEventListener('keydown', onKey);
        overlay.addEventListener('click', e => {
            if (e.target === overlay || e.target.closest('[data-close]')) close();
            else if (e.target.closest('[data-print]')) {
                document.body.classList.add('printing-slip');
                window.addEventListener('afterprint',
                    () => document.body.classList.remove('printing-slip'), { once: true });
                window.print();
            }
        });
        overlay.querySelector('[data-print]').focus();
    }

    document.addEventListener('DOMContentLoaded', () => {
        watchFades();
        watchDropTarget();
    });

    return { armConfirm, settleKpis, morph, setReport, openSlip };
})();
