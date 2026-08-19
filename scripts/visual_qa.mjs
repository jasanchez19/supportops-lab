#!/usr/bin/env node

import fs from "node:fs/promises";
import path from "node:path";
import process from "node:process";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const playwrightModule = process.env.PLAYWRIGHT_MODULE || "playwright";
const { chromium } = require(playwrightModule);

const reportPath = path.resolve(process.argv[2] || "reports/support-report.html");
const outputDir = path.resolve(process.argv[3] || "docs/images");

const viewports = [
  { name: "desktop", width: 1440, height: 1000 },
  { name: "mobile", width: 390, height: 844 },
];

const results = [];
let browser;

try {
  await fs.mkdir(outputDir, { recursive: true });
  browser = await chromium.launch({ headless: true, timeout: 10000 });
  for (const viewport of viewports) {
    const page = await browser.newPage({ viewport });
    const consoleErrors = [];
    const pageErrors = [];
    page.on("console", (message) => {
      if (message.type() === "error") consoleErrors.push(message.text());
    });
    page.on("pageerror", (error) => pageErrors.push(error.message));
    try {
      await page.goto(pathToFileURL(reportPath).href, { waitUntil: "load", timeout: 10000 });
      await page.locator("h1").waitFor({ state: "visible", timeout: 5000 });

      const overviewPath = path.join(outputDir, `support-report-${viewport.name}-overview.png`);
      await page.screenshot({ path: overviewPath, fullPage: false, timeout: 10000 });
      if (viewport.name === "desktop") {
        await page.setViewportSize({ width: 1280, height: 640 });
        await page.screenshot({
          path: path.join(outputDir, "supportops-social-preview.png"),
          fullPage: false,
          timeout: 10000,
        });
        await page.setViewportSize(viewport);
      }

      const geometry = await page.evaluate(() => {
        const overflow = [...document.querySelectorAll("body *")]
          .filter((element) => {
            if (element.closest("thead")) return false;
            const box = element.getBoundingClientRect();
            return box.width > 0 && (box.right > document.documentElement.clientWidth + 1 || box.left < -1);
          })
          .map((element) => ({ tag: element.tagName, className: element.className, text: element.textContent?.trim().slice(0, 60) }))
          .slice(0, 20);
        return {
          bodyScrollWidth: document.body.scrollWidth,
          viewportWidth: document.documentElement.clientWidth,
          overflow,
          headings: document.querySelectorAll("h1, h2, h3").length,
          tickets: document.querySelectorAll("details.ticket-detail").length,
          tableRows: document.querySelectorAll("tbody tr").length,
          diagnostics: document.querySelectorAll(".diagnostic-row").length,
        };
      });

      const ticket = page.locator("#SUP-101");
      const summary = ticket.locator("summary");
      await summary.focus();
      await page.keyboard.press("Enter");
      const keyboardOpened = await ticket.evaluate((element) => element.open);
      if (!keyboardOpened) throw new Error("Ticket detail did not open from the keyboard.");

      const screenshotPath = path.join(outputDir, `support-report-${viewport.name}.png`);
      await page.screenshot({ path: screenshotPath, fullPage: true, timeout: 10000 });
      if (viewport.name === "desktop") {
        await page.locator(".diagnostics").screenshot({
          path: path.join(outputDir, "support-report-diagnostics.png"),
          timeout: 10000,
        });
      }
      results.push({
        viewport,
        overviewScreenshot: path.relative(process.cwd(), overviewPath),
        screenshot: path.relative(process.cwd(), screenshotPath),
        consoleErrors,
        pageErrors,
        keyboardOpened,
        ...geometry,
      });
    } finally {
      await page.close();
    }
  }

  const failed = results.some(
    (result) =>
      result.consoleErrors.length ||
      result.pageErrors.length ||
      result.bodyScrollWidth > result.viewportWidth ||
      result.overflow.length ||
      result.headings < 3 ||
      result.tickets !== 8 ||
      result.tableRows !== 8 ||
      result.diagnostics !== 6 ||
      !result.keyboardOpened,
  );
  console.log(JSON.stringify({ ok: !failed, results }, null, 2));
  if (failed) process.exitCode = 1;
} finally {
  if (browser) await browser.close();
}
