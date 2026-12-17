return {
  { "LazyVim/LazyVim", opts = { colorscheme = "evergreen" } },
  {
    "folke/snacks.nvim",
    opts = {
      dashboard = {
        preset = {
          header = table.concat(vim.fn.readfile(vim.fn.expand("~/ascii")), "\n"),
        },
      },
    },
  },
}
