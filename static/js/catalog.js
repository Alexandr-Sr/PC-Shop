// Обновление каталога через Fetch API без полной перезагрузки страницы.
(() => {
    "use strict";

    const form = document.querySelector("#catalog-filters");
    const results = document.querySelector("#catalog-results");
    const status = document.querySelector("#catalog-status");
    if (!form || !results || !status) return;

    let controller = null;
    let searchTimer = null;

    function restoreFilters(url) {
        // При навигации браузера восстанавливаем поля из адресной строки.
        for (const name of ["q", "category", "sort"]) {
            form.elements.namedItem(name).value = url.searchParams.get(name) || "";
        }
    }

    async function loadCatalog(url, addHistory = true, focusResults = false) {
        clearTimeout(searchTimer);
        // Поздний ответ старого запроса не должен заменять новые результаты.
        if (controller) controller.abort();
        const current = new AbortController();
        controller = current;
        results.setAttribute("aria-busy", "true");
        status.textContent = "Загрузка товаров…";

        try {
            const response = await fetch(url, {
                headers: { "X-Requested-With": "XMLHttpRequest" },
                signal: current.signal,
            });
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            const html = await response.text();
            if (controller !== current) return;

            // Только наш HTML-фрагмент: пользовательские строки экранирует Django.
            // Не вставлять сюда произвольный пользовательский HTML.
            // CSP дополнительно запрещает встроенные скрипты и onerror/onclick.
            results.innerHTML = html;
            if (addHistory && url.href !== window.location.href) {
                window.history.pushState(null, "", url);
            }
            restoreFilters(url);
            status.textContent = "Каталог обновлён.";
            if (focusResults) {
                results.tabIndex = -1;
                results.focus({ preventScroll: true });
            }
        } catch (error) {
            if (error.name !== "AbortError" && controller === current) {
                status.textContent = "Не удалось загрузить товары. Проверьте соединение и нажмите «Найти» ещё раз.";
            }
        } finally {
            if (controller === current) {
                results.setAttribute("aria-busy", "false");
                controller = null;
            }
        }
    }

    function submitFilters() {
        const url = new URL(form.action, window.location.href);
        url.search = new URLSearchParams(new FormData(form)).toString();
        // Новые условия всегда начинают показ с первой страницы.
        loadCatalog(url);
    }

    form.addEventListener("submit", (event) => {
        event.preventDefault();
        submitFilters();
    });

    form.elements.namedItem("q").addEventListener("input", (event) => {
        clearTimeout(searchTimer);
        // Отменяем старый запрос сразу, пока пользователь вводит новый текст.
        if (controller) {
            controller.abort();
            controller = null;
            results.setAttribute("aria-busy", "false");
        }
        if (!event.isComposing) searchTimer = setTimeout(submitFilters, 350);
    });

    for (const name of ["category", "sort"]) {
        form.elements.namedItem(name).addEventListener("change", submitFilters);
    }

    // Обработчик на постоянном контейнере работает и после замены ссылок.
    results.addEventListener("click", (event) => {
        const link = event.target.closest(".pagination a");
        if (!link || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        loadCatalog(new URL(link.href), true, true);
    });

    window.addEventListener("popstate", () => {
        const url = new URL(window.location.href);
        restoreFilters(url);
        loadCatalog(url, false);
    });
})();
