private fun applyFigmaButtonTokens() {
    // Generated snippet. Review before copying into an Activity/Fragment.
    binding.btnAction.customHeight = OITokens.oiButtonSizeHg
    binding.btnAction.textSize = OITokens.oiButtonFontSizeHg
    binding.btnAction.setPadding(
        OITokens.oiButtonPaddingXHg.toPx().toInt(),
        0,
        OITokens.oiButtonPaddingXHg.toPx().toInt(),
        0
    )
    binding.btnAction.setTextColor(OITokens.oiButtonColorTextDark.toColorInt())
    binding.btnAction.background = GradientDrawable().apply {
        setColor(OITokens.oiButtonColorBgYellow.toColorInt())
        cornerRadius = OITokens.oiButtonSizeHg.toPx() / 2f
    }
    // TODO: text.fontWeight skipped: Figma value does not match default or Pad token value.
}

private fun Float.toPx(): Float = this * resources.displayMetrics.density
