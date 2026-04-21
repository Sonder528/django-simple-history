import sys
from os.path import abspath, dirname, join
from shutil import rmtree

import django
from django.conf import settings

sys.path.insert(0, abspath(dirname(__file__)))

media_root = join(abspath(dirname(__file__)), "demo_test_files")
rmtree(media_root, ignore_errors=True)

installed_apps = [
    "simple_history.tests",
    "simple_history.tests.custom_user",
    "simple_history.tests.external",
    "simple_history.registry_tests.migration_test_app",
    "simple_history",
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "django.contrib.sessions",
    "django.contrib.admin",
    "django.contrib.messages",
]


class DisableMigrations:
    def __contains__(self, item):
        return True

    def __getitem__(self, item):
        return None


DEFAULT_SETTINGS = dict(
    SECRET_KEY="demo-secret-key",
    ALLOWED_HOSTS=["localhost"],
    AUTH_USER_MODEL="custom_user.CustomUser",
    ROOT_URLCONF="simple_history.tests.urls",
    MEDIA_ROOT=media_root,
    STATIC_URL="/static/",
    INSTALLED_APPS=installed_apps,
    MIGRATION_MODULES=DisableMigrations(),
    TEMPLATES=[
        {
            "BACKEND": "django.template.backends.django.DjangoTemplates",
            "APP_DIRS": True,
            "OPTIONS": {
                "context_processors": [
                    "django.template.context_processors.request",
                    "django.contrib.auth.context_processors.auth",
                    "django.contrib.messages.context_processors.messages",
                ]
            },
        }
    ],
    STORAGES={
        "default": {
            "BACKEND": "django.core.files.storage.InMemoryStorage",
        },
    },
    DEFAULT_AUTO_FIELD="django.db.models.AutoField",
    USE_TZ=False,
    DATABASES={
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        },
    },
)

if not settings.configured:
    settings.configure(**DEFAULT_SETTINGS)

django.setup()

from django.test.utils import setup_test_environment

setup_test_environment()

from django.db import connection
from simple_history.tests.models import Poll
from django.utils import timezone
import json


def print_header(title):
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_code(code_str):
    print(f"\n>>> {code_str}")


def print_result(description, value):
    print(f"\n{description}:")
    if isinstance(value, dict):
        print(json.dumps(value, indent=2, default=str, ensure_ascii=False))
    else:
        print(f"  {value}")


def main():
    print("\n" + "#" * 80)
    print("#" + " " * 78 + "#")
    print("#   历史变更摘要接口 - 真实演示".ljust(78, " ") + "#")
    print("#" + " " * 78 + "#")
    print("#" * 80)

    with connection.schema_editor() as schema_editor:
        try:
            schema_editor.create_model(Poll)
            schema_editor.create_model(Poll.history.model)
        except Exception as e:
            print(f"创建表时可能已存在: {e}")

    today = timezone.now()

    print_header("准备工作: 创建测试数据")

    print_code('poll = Poll.objects.create(question="初始问题", pub_date=today)')
    poll = Poll.objects.create(question="初始问题", pub_date=today)

    print_result("历史记录数量", poll.history.count())

    first_record = poll.history.first()

    print_header("测试 1: 无前置记录的情况")
    print_code('first_record.changes_from_previous()')
    result = first_record.changes_from_previous()
    print_result("返回结果", result)
    print("\n说明: 第一条记录没有前一条记录，所以返回 None")

    print_header("准备修改数据")
    print_code('poll.question = "修改后的问题"')
    poll.question = "修改后的问题"
    print_code('poll.pub_date = timezone.now()')
    poll.pub_date = timezone.now()
    print_code('poll.save()')
    poll.save()

    print_result("历史记录数量", poll.history.count())

    latest_record = poll.history.latest()
    print_result("最新记录 ID", latest_record.history_id)

    print_header("测试 2: 完整变更摘要 (不指定任何筛选)")
    print_code('delta = latest_record.changes_from_previous()')
    delta = latest_record.changes_from_previous()

    print_code('delta.changed_fields')
    print_result("返回值", list(delta.changed_fields))

    print_code('delta.changes')
    for i, change in enumerate(delta.changes):
        print(f"\n  第 {i+1} 个变更 (ModelChange 对象):")
        print(f"    change.field = {repr(change.field)}")
        print(f"    change.old   = {repr(change.old)}")
        print(f"    change.new   = {repr(change.new)}")

    print_code('delta.to_dict()')
    delta_dict = delta.to_dict()
    print_result("返回值", delta_dict)

    print_header("测试 3: 按排除字段过滤 (excluded_fields)")
    print_code('delta = latest_record.changes_from_previous(excluded_fields=["pub_date"])')
    delta_exclude = latest_record.changes_from_previous(excluded_fields=["pub_date"])

    print_code('delta_exclude.changed_fields')
    print_result("返回值", list(delta_exclude.changed_fields))

    print_code('delta_exclude.changes')
    for i, change in enumerate(delta_exclude.changes):
        print(f"\n  第 {i+1} 个变更:")
        print(f"    field: {repr(change.field)}")
        print(f"    old:   {repr(change.old)}")
        print(f"    new:   {repr(change.new)}")

    print_code('delta_exclude.to_dict()')
    exclude_dict = delta_exclude.to_dict()
    print_result("返回值", exclude_dict)

    print_header("测试 4: 按包含字段过滤 (included_fields)")
    print_code('delta = latest_record.changes_from_previous(included_fields=["question"])')
    delta_include = latest_record.changes_from_previous(included_fields=["question"])

    print_code('delta_include.changed_fields')
    print_result("返回值", list(delta_include.changed_fields))

    print_code('delta_include.changes')
    for i, change in enumerate(delta_include.changes):
        print(f"\n  第 {i+1} 个变更:")
        print(f"    field: {repr(change.field)}")
        print(f"    old:   {repr(change.old)}")
        print(f"    new:   {repr(change.new)}")

    print_code('delta_include.to_dict()')
    include_dict = delta_include.to_dict()
    print_result("返回值", include_dict)

    print_header("演示完成 - 接口使用总结")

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

    print("\n" + "#" * 80)
    print("#" + " " * 78 + "#")
    print("#   演示结束".ljust(78, " ") + "#")
    print("#" + " " * 78 + "#")
    print("#" * 80 + "\n")


if __name__ == "__main__":
    main()
