import { Box, Heading, IconButton, useDisclosure, HStack, Flex } from "@chakra-ui/react"
import { useState } from "react"
import { createFileRoute } from "@tanstack/react-router"
import { BarChart2 } from 'lucide-react';
import CustomDrawer from "@/components/Map/CustomDrawer";
import { HeaderMenu } from "@/components/Map/HeaderMenu";
export const Route = createFileRoute("/_layout/maps")({
  component: Maps,
})

function Maps() {
  const [timeFilter, setTimeFilter] = useState('last-hour')
  const { open, onOpen, onClose } = useDisclosure();
  console.log(timeFilter)
  return(
    <Box w="100%" flex="1">
      <Flex justify="space-between">
        <Heading size="lg">خريطة مرور عمان</Heading>
        <HStack wrap="wrap">
          <HeaderMenu setTimeFilter={setTimeFilter} />
          <IconButton
            size="sm"
            colorScheme="blue"
            onClick={onOpen}
          >
            <BarChart2 size={16} />
          </IconButton>
        </HStack>
      </Flex>
      <CustomDrawer isOpen={open} onClose={onClose} />
    </Box>
  )
}