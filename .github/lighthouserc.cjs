const path = require("node:path")

module.exports = {
  ci: {
    collect: {
      staticDistDir: path.resolve(__dirname, "../src/HexletCalendar.Web/dist"),
      numberOfRuns: 3,
      settings: {
        onlyCategories: ["performance"],
      },
    },
    upload: {
      target: "filesystem",
      outputDir: "./lighthouse",
    },
  },
}
