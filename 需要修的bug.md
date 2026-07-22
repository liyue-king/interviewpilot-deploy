# 这是第一个，面试界面，的回答问题

WHERE interview_sessions.id = %(pk_1)s

2026-07-05 21:20:11,471 INFO sqlalchemy.engine.Engine [cached since 25.76s ago] {'pk_1': 70}

2026-07-05 21:20:13,717 INFO sqlalchemy.engine.Engine ROLLBACK

INFO:     127.0.0.1:2290 - "POST /api/v1/interview/answer HTTP/1.1" 500 Internal Server Error

ERROR:    Exception in ASGI application

Traceback (most recent call last):

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\uvicorn\protocols\http\h11_impl.py", line 415, in run_asgi

​    result = await app(  # type: ignore[func-returns-value]

​             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

​        self.scope, self.receive, self.send

​        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

​    )

​    ^

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\uvicorn\middleware\proxy_headers.py", line 62, in __call__

​    return await self.app(scope, receive, send)

​           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\applications.py", line 1163, in __call__

​    await super().__call__(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\applications.py", line 90, in __call__

​    await self.middleware_stack(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\middleware\errors.py", line 186, in __call__

​    raise exc

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\middleware\errors.py", line 164, in __call__

​    await self.app(scope, receive, _send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\middleware\cors.py", line 96, in __call__

​    await self.simple_response(scope, receive, send, request_headers=headers)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\middleware\cors.py", line 154, in simple_response

​    await self.app(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\middleware\exceptions.py", line 63, in __call__

​    await wrap_app_handling_exceptions(self.app, conn)(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\_exception_handler.py", line 53, in wrapped_app

​    raise exc

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\_exception_handler.py", line 42, in wrapped_app

​    await app(scope, receive, sender)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\middleware\asyncexitstack.py", line 18, in __call__

​    await self.app(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\routing.py", line 660, in __call__

​    await self.middleware_stack(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 2531, in app

​    await route.handle(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 1700, in handle

​    await self.original_router.handle(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 2586, in handle

​    await included_router._handle_selected(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 1720, in _handle_selected

​    await original_route.handle(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 1239, in handle

​    await app(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 150, in app

​    await wrap_app_handling_exceptions(app, request)(scope, receive, send)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\_exception_handler.py", line 53, in wrapped_app

​    raise exc

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\starlette\_exception_handler.py", line 42, in wrapped_app

​    await app(scope, receive, sender)

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 136, in app

​    response = await f(request)

​               ^^^^^^^^^^^^^^^^

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 690, in app

​    raw_response = await run_endpoint_function(

​                   ^^^^^^^^^^^^^^^^^^^^^^^^^^^^

​    ...<3 lines>...

​    )

​    ^

  File "D:\work\InterviewPilot\.venv\Lib\site-packages\fastapi\routing.py", line 344, in run_endpoint_function

​    return await dependant.call(**values)

​           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

  File "D:\work\InterviewPilot\backend\app\api\interview.py", line 56, in submit_answer

​    result = await InterviewService.submit_answer(

​             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

​    ...<5 lines>...

​    )

​    ^

  File "D:\work\InterviewPilot\backend\app\services\interview.py", line 294, in submit_answer

​    is_complete = len(user_answer) > 30

​                  \~~~^^^^^^^^^^^^^

TypeError: object of type 'NoneType' has no len()


# 第二个：面试界面没有语音，可能是语音识别接口调用出错

# 第三个，面试界面没有文字，就是题目并没有显示

# 你在好好把面试界面进行联调一下，顺便加一些功能，也可以修改的更完美

# 然后再把用户界面的修改功能做一下

# 再加上一个可以更换用户头像的功能

# 再加上可以更改用户名字的功能

# 然后更改下面试报告界面能力多维度分析，不要再是假数据了，然后右边的能力雷达也是假数据

# 然后注册界面也出问题了

INFO:     127.0.0.1:13779 - "POST /api/v1/user/register HTTP/1.1" 422 Unprocessable Content

现在注册不了，用户

