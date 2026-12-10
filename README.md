# ANSI 注入

![result](result.png)

> 示例代码见 [output](output)

## 原理

### `output` 的结构

1. **第 1 行** 是注释，注释内容中包含用于清行、隐藏文本和光标、进入备用屏幕的 ANSI 控制序列。
2. **第 2 行** 是原始的 Python 代码。
3. **第 3 行起** 也是注释，先包含退出备用屏幕和恢复光标的控制序列，然后输出图案注释。图案的每行都是 `#<控制序列><图案文本><颜色重置>` 这种格式。

### 运行 `cat output`

`cat output` 把 `output` 的内容原样送到终端。终端读到开头的控制序列后，会清除当前行、隐藏光标并切换到备用屏幕，因此随后输出的源码进入备用屏幕。读到代码后的注释时，终端切回原屏幕并恢复光标。接着，每行图案前的控制序列会把光标移到行首并清除该行，从而擦掉刚输出的注释标记，然后再显示图案。

### 运行 `python output`

`python output` 会直接跳过 `output` 中的注释，包括其中的控制序列和图案。此后解释器照常执行中间的源码。

## 使用

注入 ANSI 控制序列：

```sh
python ansi-injection.py art.txt source.py --force -c red
```

完整的参数说明请运行 `python ansi-injection.py -h` 查看。

比较 `cat` 输出和实际执行结果：

```sh
cat output && echo '---' && python output
```

另外，`cat -v` 会将 ESC 显示为 `^[`，可以防止 ANSI 控制序列被终端转义：

```sh
cat -v output
```

这样就可以看到完整的控制序列和源码了。
