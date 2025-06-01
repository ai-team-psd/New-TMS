import { Box, Card, Flex, Stat, Text } from "@chakra-ui/react"
import type { DivideIcon } from "lucide-react"


interface StatCardProps {
  title: string
  value: string
  change: number
  icon: typeof DivideIcon
  color: string
}

export const StatCard = ({
  title,
  value,
  change,
  icon: Icon,
  color,
}: StatCardProps) => {
  return (
    <Card.Root bg="#1f2937" borderWidth="1px" borderColor="gray.700">
      <Card.Body>
        <Flex justify="space-between" align="center">
          <Stat.Root>
            <Stat.Label fontSize="sm" color="gray.400">
              {title}
            </Stat.Label>
            <Stat.ValueText
              fontSize="2xl"
              fontWeight="bold"
              mt={1}
              color="gray.200"
            >
              {value}
            </Stat.ValueText>
            <Stat.HelpText display="flex" alignItems="center" gap={1}>
              {/* <Box borderWidth={"1px"} borderColor={"gray.500"} borderRadius={"md"} p={1}> */}
              <Icon size={16} color={change > 0 ? "#48BB78" : "#E53E3E"} />
              {/* </Box> */}
              <Text color={change > 0 ? "green.500" : "red.500"}>
                {Math.abs(change)}%
              </Text>
              <Text color="gray.400">منذ الساعة الماضية</Text>
            </Stat.HelpText>
          </Stat.Root>
          <Box
            p={3}
            borderRadius="lg"
            bg={`${color}.900`}
            color={`${color}.200`}
            borderWidth={"1px"}
            borderColor={"gray.500"}
          >
            <Icon size={24} />
          </Box>
        </Flex>
      </Card.Body>
    </Card.Root>
  )
}
