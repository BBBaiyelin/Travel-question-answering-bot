# Skill 开发指南

所有 Skill 需要继承或实现以下接口：

```python
class BaseSkill:
    name: str
    description: str

    def invoke(self, query: str) -> SkillResult:
        raise NotImplementedError
```

网页查询 Skill 必须返回 `fetched_at` 字段，并在最终回答中通过 `[网页查询-YYYY-MM-DD]` 标注信息时效性。

