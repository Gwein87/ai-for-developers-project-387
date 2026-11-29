module.exports = {
  ci: {
    collect: {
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
