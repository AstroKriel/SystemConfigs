-- General scrolling with mouse
vim.keymap.set("n", "<ScrollWheelDown>", "<Cmd>keepjumps normal! gj0<CR>", { silent = true })
vim.keymap.set("n", "<ScrollWheelUp>",   "<Cmd>keepjumps normal! gk0<CR>", { silent = true })

-- File tree toggle
vim.keymap.set("n", "<leader>e", "<cmd>NvimTreeToggle<CR>", { desc = "Toggle file explorer" })

-- LSP hover popup
vim.keymap.set("n", "K", vim.lsp.buf.hover, { desc = "LSP Hover" })
vim.keymap.set("n", "<leader>k", function()
  vim.cmd("pclose")
end, { desc = "Close hover popup" })

-- .