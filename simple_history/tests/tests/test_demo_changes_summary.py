"""
历史变更摘要接口真实演示测试
运行方式: python runtests.py
"""
from django.test import TestCase
from simple_history.tests.models import Poll
from django.utils import timezone
import json


class DemoChangeSummaryTest(TestCase):
    def test_demo_changes_summary(self):
        self._print_header("历史变更摘要接口 - 真实演示")

        today = timezone.now()

        self._print_header("准备工作: 创建测试数据")

        self._print_code('poll = Poll.objects.create(question="初始问题", pub_date=today)')
        poll = Poll.objects.create(question="初始问题", pub_date=today)

        self._print_result("历史记录数量", poll.history.count())

        first_record = poll.history.first()

        self._print_header("测试 1: 无前置记录的情况")
        self._print_code('first_record.changes_from_previous()')
        result = first_record.changes_from_previous()
        self._print_result("返回结果", result)
        print("\n说明: 第一条记录没有前一条记录，所以返回 None")
        self.assertIsNone(result)

        self._print_header("准备修改数据")
        self._print_code('poll.question = "修改后的问题"')
        poll.question = "修改后的问题"
        self._print_code('poll.pub_date = timezone.now()')
        poll.pub_date = timezone.now()
        self._print_code('poll.save()')
        poll.save()

        self._print_result("历史记录数量", poll.history.count())

        latest_record = poll.history.latest()
        self._print_result("最新记录 ID", latest_record.history_id)

        self._print_header("测试 2: 完整变更摘要 (不指定任何筛选)")
        self._print_code('delta = latest_record.changes_from_previous()')
        delta = latest_record.changes_from_previous()

        self._print_code('delta.changed_fields')
        self._print_result("返回值", list(delta.changed_fields))

        self._print_code('delta.changes')
        for i, change in enumerate(delta.changes):
            print(f"\n  第 {i+1} 个变更 (ModelChange 对象):")
            print(f"    change.field = {repr(change.field)}")
            print(f"    change.old   = {repr(change.old)}")
            print(f"    change.new   = {repr(change.new)}")

        self._print_code('delta.to_dict()')
        delta_dict = delta.to_dict()
        self._print_result("返回值", delta_dict)
        self.assertEqual(delta_dict["changed_fields"], ["pub_date", "question"])
        self.assertEqual(len(delta_dict["changes"]), 2)

        self._print_header("测试 3: 按排除字段过滤 (excluded_fields)")
        self._print_code('delta = latest_record.changes_from_previous(excluded_fields=["pub_date"])')
        delta_exclude = latest_record.changes_from_previous(excluded_fields=["pub_date"])

        self._print_code('delta_exclude.changed_fields')
        self._print_result("返回值", list(delta_exclude.changed_fields))

        self._print_code('delta_exclude.changes')
        for i, change in enumerate(delta_exclude.changes):
            print(f"\n  第 {i+1} 个变更:")
            print(f"    field: {repr(change.field)}")
            print(f"    old:   {repr(change.old)}")
            print(f"    new:   {repr(change.new)}")

        self._print_code('delta_exclude.to_dict()')
        exclude_dict = delta_exclude.to_dict()
        self._print_result("返回值", exclude_dict)
        self.assertEqual(exclude_dict["changed_fields"], ["question"])
        self.assertEqual(len(exclude_dict["changes"]), 1)

        self._print_header("测试 4: 按包含字段过滤 (included_fields)")
        self._print_code('delta = latest_record.changes_from_previous(included_fields=["question"])')
        delta_include = latest_record.changes_from_previous(included_fields=["question"])

        self._print_code('delta_include.changed_fields')
        self._print_result("返回值", list(delta_include.changed_fields))

        self._print_code('delta_include.changes')
        for i, change in enumerate(delta_include.changes):
            print(f"\n  第 {i+1} 个变更:")
            print(f"    field: {repr(change.field)}")
            print(f"    old:   {repr(change.old)}")
            print(f"    new:   {repr(change.new)}")

        self._print_code('delta_include.to_dict()')
        include_dict = delta_include.to_dict()
        self._print_result("返回值", include_dict)
        self.assertEqual(include_dict["changed_fields"], ["question"])
        self.assertEqual(len(include_dict["changes"]), 1)

        self._print_header("演示完成 - 接口使用总结")

        print("""
1. 调用方式:
   record.changes_from_previous()                    # 完整变更
   record.changes_from_previous(excluded_fields=[])  # 排除指定字段
   record.changes_from_previous(included_fields=[])  # 只包含指定字段

2. 返回值:
   - 如果没有前一条记录: 返回 None
   - 否则返回: ModelDelta 对象

3. ModelDelta 对象属性:
   delta.changed_fields  # 变更的字段名列表 (list)
   delta.changes         # ModelChange 对象列表 (list)
   delta.old_record      # 旧的历史记录
   delta.new_record      # 新的历史记录
   delta.to_dict()       # 转换为字典 (JSON 可序列化)

4. ModelChange 对象属性:
   change.field  # 字段名 (str)
   change.old    # 旧值
   change.new    # 新值
   change.to_dict() # 转换为字典

5. 优先级规则:
   - excluded_fields 优先于 included_fields
   - 如果同时指定，字段在 excluded_fields 中则会被排除
""")

        self._print_header("演示结束")
        print("\n所有测试通过！")

    def _print_header(self, title):
        print("\n" + "=" * 80)
        print(f"  {title}")
        print("=" * 80)

    def _print_code(self, code_str):
        print(f"\n>>> {code_str}")

    def _print_result(self, description, value):
        print(f"\n{description}:")
        if isinstance(value, dict):
            print(json.dumps(value, indent=2, default=str, ensure_ascii=False))
        else:
            print(f"  {value}")
