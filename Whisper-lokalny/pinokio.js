module.exports = {
  title: "Whisper Batch UI",
  description: "Transkrypcja całych folderów audio z zapisem JSON obok oryginałów",
  menu: async (kernel, info) => {
    let running = info.running("run.json")
    if (running) {
      let local = info.local("run.json")
      if (local && local.url) {
        return [
          {
            default: true,
            icon: "fa-solid fa-plug",
            text: "Whisper UI",
            href: local.url
          },
          {
            icon: "fa-solid fa-terminal",
            text: "Terminal",
            href: "run.json"
          }
        ]
      }
      return [
        {
          default: true,
          icon: "fa-solid fa-terminal",
          text: "Terminal",
          href: "run.json"
        }
      ]
    }
    return [
      {
        default: true,
        icon: "fa-solid fa-power-off",
        text: "Uruchom Whisper UI",
        href: "run.json"
      }
    ]
  }
}