# FindCars · car-finder

Англоязычный статический сайт по [исходному ТЗ](car-finder-spec.md). Главная, форма поиска объявлений о подержанных автомобилях, цены и гарантии, FAQ, контакты и три юридических черновика. HTML, CSS, JavaScript и сгенерированная иллюстрация drive.webp без сборки.

## Запуск

Из корня проекта выполните `python3 -m http.server 8000` и откройте http://localhost:8000/index.html?ref=TEST15. При переходе к заявке код появится в Referral code.

## Перед запуском для клиентов

1. В `js/site.js` замените `FORMSPREE_FORM_URL_HERE` на HTTPS-адрес формы Formspree. Поле Service принимает значения Car или Contact. Проверьте правила хранения данных.
2. Создайте Stripe Payment Link на разовый платёж $299 USD и замените `STRIPE_PAYMENT_LINK_HERE` на полученный HTTPS-адрес. Используйте только публичные ссылки. До настройки заявки не отправляются. После успешного ответа Formspree клиент переходит на Stripe. Контактная форма не требует Stripe.
3. Проверьте отправку с тестовыми данными и тестовым платежом. Заявка может остаться неоплаченной, сверяйте платежи вручную. Сайт сам не подтверждает оплату.
4. Добавьте реальные контактные данные и реквизиты компании. Согласуйте agreement.html, terms.html и privacy.html с юристом до сбора данных.

## GitHub Pages

Поместите файлы в ветку main на GitHub. В Settings → Pages → Build and deployment выберите Deploy from a branch, main, /(root), затем Save. После завершения публикации откройте адрес из Pages. Все пути относительные. Исходное ТЗ в корне также будет публичным.

## Этап 2

- Регистрация по email, кабинет и статусы заявок.
- Stripe Checkout, подтверждение оплаты и автоматические возвраты.
- Выдача ссылок и кодов, учёт рекомендаций и разовых выплат $20.
- Панель администратора для заявок, статусов, загрузки трёх вариантов и отчётов Carfax.

Страницы в папке `cars/` перенаправляют старые ссылки на основной сайт. Предыдущая версия сохранена в ветке `backup-three-services`.

### Vehicle catalog

`js/vehicles.js` includes make and model names adapted from [US Car Models Data, 1992–2026](https://github.com/abhionlyone/us-car-models-data) by Abhilash Reddy, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Year and body style fields were removed, names normalized and deduplicated, and additional model families and international brands added. Coverage varies by year and market.

Brand strip assets are from [Simple Icons v13](https://github.com/simple-icons/simple-icons/tree/13.0.0) (navy fill) and [Car Logos Dataset](https://github.com/filippofilip95/car-logos-dataset) (GMC). Trademarks belong to their respective owners.
