local function make_transparent()
  for _, group in ipairs({
    "Normal",
    "NormalNC",
    "NormalFloat",
    "SignColumn",
    "EndOfBuffer",
    "SnacksNormal",
    "SnacksNormalNC",
    "SnacksDashboardNormal",
  }) do
    vim.api.nvim_set_hl(0, group, { bg = "none" })
  end
end

vim.api.nvim_create_autocmd("ColorScheme", { callback = make_transparent })
make_transparent()
