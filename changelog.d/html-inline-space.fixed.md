- **The space between two inline HTML elements is kept.** `<b>a</b> <i>b</i>` became
  `**a**_b_`: text that was only whitespace was dropped wherever it stood, so words in
  neighboring `<span>`, `<b>`, `<i>` or `<a>` elements ran together. Whitespace beside a
  block, a line break or the edge of its parent is still dropped.
