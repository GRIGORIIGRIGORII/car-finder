# FindCars · car-finder

Англоязычный статический сайт по [исходному ТЗ](car-finder-spec.md). Главная, форма поиска объявлений о подержанных автомобилях, цены и гарантии, FAQ, контакты и три юридических черновика. HTML, CSS, JavaScript и сгенерированная иллюстрация drive.webp без сборки.

## Запуск

Из корня проекта выполните `python3 -m http.server 8000` и откройте http://localhost:8000/index.html?ref=TEST15. При переходе к заявке код появится в Referral code.

## Серверная версия

[Настройка и проверка](server/README.md). В GitHub Pages работает только статическая демонстрация. Не размещайте в репозитории ключи, файлы БД или данные клиентов. В серверной версии заявка проходит ручную проверку до тестовой оплаты.

Страницы в папке `cars/` перенаправляют старые ссылки на основной сайт. Предыдущая версия сохранена в ветке `backup-three-services`.

### Vehicle catalog

`js/vehicles.js` includes make and model names adapted from [US Car Models Data, 1992–2026](https://github.com/abhionlyone/us-car-models-data) by Abhilash Reddy, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Year and body style fields were removed, names normalized and deduplicated, and additional model families and international brands added. Coverage varies by year and market.

Brand strip assets are from [Simple Icons v13](https://github.com/simple-icons/simple-icons/tree/13.0.0) (navy fill) and [Car Logos Dataset](https://github.com/filippofilip95/car-logos-dataset) (GMC). Trademarks belong to their respective owners.
