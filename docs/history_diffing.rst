History Diffing
===============

When you have two instances of the same historical model
(such as the ``HistoricalPoll`` example above),
you can perform a diff using the ``diff_against()`` method to see what changed.
This will return a ``ModelDelta`` object with the following attributes:

- ``old_record`` and ``new_record``: The old and new history records
- ``changed_fields``: A list of the names of all fields that were changed between
  ``old_record`` and ``new_record``, in alphabetical order
- ``changes``: A list of ``ModelChange`` objects - one for each field in
  ``changed_fields``, in the same order.
  These objects have the following attributes:

  - ``field``: The name of the changed field
    (this name is equal to the corresponding field in ``changed_fields``)
  - ``old`` and ``new``: The old and new values of the changed field

    - For many-to-many fields, these values will be lists of dicts from the through
      model field names to the primary keys of the through model's related objects.
      The lists are sorted by the value of the many-to-many related object.

This may be useful when you want to construct timelines and need to get only
the model modifications.

.. code-block:: python

    poll = Poll.objects.create(question="what's up?")
    poll.question = "what's up, man?"
    poll.save()

    new_record, old_record = poll.history.all()
    delta = new_record.diff_against(old_record)
    for change in delta.changes:
        print(f"'{change.field}' changed from '{change.old}' to '{change.new}'")

    # Output:
    # 'question' changed from 'what's up?' to 'what's up, man?'

``diff_against()`` also accepts the following additional arguments:

- ``excluded_fields`` and ``included_fields``: These can be used to either explicitly
  exclude or include fields from being diffed, respectively.
- ``foreign_keys_are_objs``:

  - If ``False`` (default): The diff will only contain the raw primary keys of any
    ``ForeignKey`` fields.
  - If ``True``: The diff will contain the actual related model objects instead of just
    the primary keys.
    Deleted related objects (both foreign key objects and many-to-many objects)
    will be instances of ``DeletedObject``, which only contain a ``model`` field with a
    reference to the deleted object's model, as well as a ``pk`` field with the value of
    the deleted object's primary key.

    Note that this will add extra database queries for each related field that's been
    changed - as long as the related objects have not been prefetched
    (using e.g. ``select_related()``).

  A couple examples showing the difference:

  .. code-block:: python

      # --- Effect on foreign key fields ---

      whats_up = Poll.objects.create(pk=15, name="what's up?")
      still_around = Poll.objects.create(pk=31, name="still around?")

      choice = Choice.objects.create(poll=whats_up)
      choice.poll = still_around
      choice.save()

      new, old = choice.history.all()

      default_delta = new.diff_against(old)
      # Printing the changes of `default_delta` will output:
      # 'poll' changed from '15' to '31'

      delta_with_objs = new.diff_against(old, foreign_keys_are_objs=True)
      # Printing the changes of `delta_with_objs` will output:
      # 'poll' changed from 'what's up?' to 'still around?'

      # Deleting all the polls:
      Poll.objects.all().delete()
      delta_with_objs = new.diff_against(old, foreign_keys_are_objs=True)
      # Printing the changes of `delta_with_objs` will now output:
      # 'poll' changed from 'Deleted poll (pk=15)' to 'Deleted poll (pk=31)'


      # --- Effect on many-to-many fields ---

      informal = Category.objects.create(pk=63, name="informal questions")
      whats_up.categories.add(informal)

      new = whats_up.history.latest()
      old = new.prev_record

      default_delta = new.diff_against(old)
      # Printing the changes of `default_delta` will output:
      # 'categories' changed from [] to [{'poll': 15, 'category': 63}]

      delta_with_objs = new.diff_against(old, foreign_keys_are_objs=True)
      # Printing the changes of `delta_with_objs` will output:
      # 'categories' changed from [] to [{'poll': <Poll: what's up?>, 'category': <Category: informal questions>}]

      # Deleting all the categories:
      Category.objects.all().delete()
      delta_with_objs = new.diff_against(old, foreign_keys_are_objs=True)
      # Printing the changes of `delta_with_objs` will now output:
      # 'categories' changed from [] to [{'poll': <Poll: what's up?>, 'category': DeletedObject(model=<class 'models.Category'>, pk=63)}]


Convenience Method: ``changes_from_previous()``
------------------------------------------------

When you want to compare a historical record with the immediately preceding one,
you can use the ``changes_from_previous()`` convenience method instead of manually
retrieving the previous record and calling ``diff_against()``.

This method automatically finds the previous record using ``prev_record`` and
compares it with the current record. If there is no previous record (i.e., this is
the first record), it returns ``None``.

``changes_from_previous()`` accepts the same arguments as ``diff_against()``:
``excluded_fields``, ``included_fields``, and ``foreign_keys_are_objs``.

.. code-block:: python

    poll = Poll.objects.create(question="what's up?")
    poll.question = "what's up, man?"
    poll.save()
    poll.question = "what's going on?"
    poll.save()

    # Get the latest record and compare with the previous one
    latest_record = poll.history.latest()
    delta = latest_record.changes_from_previous()

    if delta:
        for change in delta.changes:
            print(f"'{change.field}' changed from '{change.old}' to '{change.new}'")

        # Output:
        # 'question' changed from 'what's up, man?' to 'what's going on?'

    # First record has no previous record
    first_record = poll.history.earliest()
    delta = first_record.changes_from_previous()
    print(delta)  # Output: None

    # Using excluded_fields
    delta = latest_record.changes_from_previous(excluded_fields=["pub_date"])

    # Using included_fields
    delta = latest_record.changes_from_previous(included_fields=["question"])

    # Using foreign_keys_are_objs
    delta = latest_record.changes_from_previous(foreign_keys_are_objs=True)


Serializing Changes: ``to_dict()`` Method
-------------------------------------------

Both ``ModelDelta`` and ``ModelChange`` objects provide a ``to_dict()`` method
that converts them into dictionaries, which is useful for:

- JSON serialization (for APIs, logging, etc.)
- Easier programmatic access to change data
- Storing change summaries in databases or caches

``ModelDelta.to_dict()``
^^^^^^^^^^^^^^^^^^^^^^^^^

Converts a ``ModelDelta`` object to a dictionary with the following structure:

- ``changed_fields``: List of field names that were changed
- ``changes``: List of dictionaries, each representing a field change (see ``ModelChange.to_dict()``)
- ``old_record``: Dictionary with metadata about the old record (history_id, history_date, history_type, etc.)
- ``new_record``: Dictionary with metadata about the new record

``ModelChange.to_dict()``
^^^^^^^^^^^^^^^^^^^^^^^^^^

Converts a ``ModelChange`` object to a dictionary with:

- ``field``: The name of the changed field
- ``old``: The old value (properly serialized)
- ``new``: The new value (properly serialized)

Special value handling:

- ``DeletedObject`` instances are converted to ``{'deleted_object': True, 'model': 'app.ModelName', 'pk': value}``
- Model instances are converted to ``{'model': 'app.ModelName', 'pk': value, 'str': 'string representation'}``
- Lists (for many-to-many fields) are recursively processed

``DeletedObject.to_dict()``
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Converts a ``DeletedObject`` instance to a dictionary with:

- ``deleted_object``: Always ``True``
- ``model``: The model's label (e.g., ``'tests.Poll'``)
- ``pk``: The primary key value

Usage Examples
^^^^^^^^^^^^^^

.. code-block:: python

    import json

    poll = Poll.objects.create(question="what's up?")
    poll.question = "what's up, man?"
    poll.save()

    new_record, old_record = poll.history.all()
    delta = new_record.diff_against(old_record)

    # Convert ModelDelta to dict
    delta_dict = delta.to_dict()
    print(json.dumps(delta_dict, indent=2))

    # Output:
    # {
    #   "changed_fields": ["question"],
    #   "changes": [
    #     {
    #       "field": "question",
    #       "old": "what's up?",
    #       "new": "what's up, man?"
    #     }
    #   ],
    #   "old_record": {
    #     "history_id": 1,
    #     "history_date": "2024-01-01T12:00:00+00:00",
    #     "history_type": "+",
    #     "history_user_id": null,
    #     "history_change_reason": null
    #   },
    #   "new_record": {
    #     "history_id": 2,
    #     "history_date": "2024-01-01T12:05:00+00:00",
    #     "history_type": "~",
    #     "history_user_id": null,
    #     "history_change_reason": null
    #   }
    # }

    # Convert individual ModelChange to dict
    for change in delta.changes:
        change_dict = change.to_dict()
        print(f"Field: {change_dict['field']}")
        print(f"Old: {change_dict['old']}")
        print(f"New: {change_dict['new']}")

    # Using changes_from_previous() with to_dict()
    latest_record = poll.history.latest()
    delta = latest_record.changes_from_previous()
    if delta:
        delta_dict = delta.to_dict()
        # Process or serialize delta_dict...
