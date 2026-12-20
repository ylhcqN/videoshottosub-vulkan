import onnxruntime as ort
import onnxruntime_ep_migraphx as m

# ⚠️ 必须显式注册，否则 MIGraphXExecutionProvider 不可用
for name, path in zip(m.get_ep_names(), m.get_library_paths()):
    ort.register_execution_provider_library(name, path)

# 验证是否注册成功
print(ort.get_available_providers())
# 期望输出包含: 'MIGraphXExecutionProvider'
