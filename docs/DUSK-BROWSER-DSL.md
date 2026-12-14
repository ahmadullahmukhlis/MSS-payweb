# Add fluent Playwright browser testing DSL

Install the existing browser extra and run playwright install chromium. Use with browser_session('http://127.0.0.1:8000') as browser, then browser.visit('/login').type('#email', 'test@example.org').click('#submit').assert_visible('#status'). Assertions use Playwright auto-waiting; sessions own and close isolated contexts. Navigation inputs must be relative paths, but browser pages can still follow redirects and load external resources. Use test environments only. Mocked regression tests are included; live browser execution remains required.
