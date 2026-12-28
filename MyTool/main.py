from vkbottle import Bot
from config import myToken
from utils.logger import logger
from handlers import start, echo, states, states2
from keyboards import keyboards, project, dynamickb, catalogkb

x=1,2+1,2
    
async def saveMethodica():
    bot = Bot(token=myToken)
    logger.info(f'Bot launched. If the PC is turned off or the proccess is paused, you can launch the project for the rest to use. Testing env... {x}')
    # await echo.register_handlers(bot)
    await start.registerhandlers(bot)
    # await states.register_handlers(bot)
    # await keyboards.register_handlers(bot)
    # await project.registerhandlers(bot)
    # await dynamickb.register_handlers(bot)
    await catalogkb.register_handlers(bot)
    logger.info('Integrated ~/Desktop/bot/MyTool/handlers successfully')
    await bot.run_polling()
if __name__ == '__main__':
    import asyncio
    asyncio.run(saveMethodica())
    
