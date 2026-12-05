# docs

`demo.gif` 由真实终端输出渲染，不是录屏：

```powershell
python _factory\term2gif.py --out skill-lint\docs\demo.gif --title "skill-lint" `
  --display "skill-lint check examples" --cwd skill-lint -- python -m skill_lint check examples
```

改过 CLI 输出格式就重新生成一次，然后自己看一眼最后一帧（中文缺字形会显示成方框）。